"""Persistent unified conversation, navigation, cart, checkout, AI & PDF order handling."""

import json
import re
import secrets
from datetime import date, datetime
from html import escape

import frappe
from frappe.utils import add_days, add_to_date, flt, get_datetime, getdate, now_datetime, strip_html, today

from furniture360.api import ai_order
from furniture360.api import erp_queries as erp
from furniture360.api.telegram_bot import keyboards as kb
from furniture360.api.telegram_bot import messages as msg

DEFAULT_FILTERS = {
	"wood_type": None,
	"min_price": None,
	"max_price": None,
	"in_stock": False,
	"sort_by": None,
}


def reply(text, keyboard=None, edit=False, photo=None, document_pdf=None, reply_keyboard=None):
	out = {"text": text, "keyboard": keyboard, "edit": edit}
	if photo:
		out["photo"] = photo
	if document_pdf:
		out["document_pdf"] = document_pdf
	if reply_keyboard:
		out["reply_keyboard"] = reply_keyboard
	return out


def state_of(entry):
	data = json.loads(entry.conversation_state or "{}")
	if "language" not in data:
		data["language"] = "en"
	if "filters" not in data:
		data["filters"] = dict(DEFAULT_FILTERS)
	if "checkout" not in data:
		data["checkout"] = {}
	if "history" not in data:
		data["history"] = []
	return data


def save_state(entry, state):
	entry.conversation_state = json.dumps(state, ensure_ascii=False, default=str)


def lang_of(entry):
	lang = state_of(entry).get("language", "en")
	return lang if lang in msg.SUPPORTED_LANGUAGES else "en"


def _last_language(sender, chat, customer):
	rows = frappe.get_list(
		"AI Smart Order Entry",
		filters={"telegram_user_id": str(sender), "telegram_chat_id": str(chat), "customer": customer},
		fields=["conversation_state"],
		order_by="creation desc",
		limit_page_length=1,
	)
	if rows:
		st = json.loads(rows[0].conversation_state or "{}")
		if st.get("language") in msg.SUPPORTED_LANGUAGES:
			return st["language"]
	if customer and frappe.get_meta("Customer").has_field("custom_preferred_language"):
		cust_lang = frappe.db.get_value("Customer", customer, "custom_preferred_language")
		if cust_lang in msg.SUPPORTED_LANGUAGES:
			return cust_lang
	return "en"


def current_entry(sender, chat, customer):
	rows = frappe.get_list(
		"AI Smart Order Entry",
		filters={"telegram_user_id": str(sender), "telegram_chat_id": str(chat)},
		pluck="name",
		order_by="creation desc",
		limit_page_length=1,
	)
	if rows:
		entry = frappe.get_doc("AI Smart Order Entry", rows[0])
		# Mapping changes invalidate previous private conversations and confirmations.
		if entry.customer == customer:
			return entry
	return new_entry(sender, chat, customer)


def new_entry(sender, chat, customer, preserve_language=None):
	lang = preserve_language or _last_language(sender, chat, customer)
	initial_state = {
		"language": lang,
		"screen": "home",
		"history": [],
		"filters": dict(DEFAULT_FILTERS),
		"checkout": {},
	}
	return frappe.get_doc(
		{
			"doctype": "AI Smart Order Entry",
			"telegram_user_id": str(sender),
			"telegram_chat_id": str(chat),
			"customer": customer,
			"processing_status": "Open",
			"conversation_state": json.dumps(initial_state),
			"created_at": now_datetime(),
		}
	).insert()


def _ensure_open_entry(entry, sender, chat, customer):
	"""Move off an Ordered/Cancelled entry to a fresh Open entry while preserving language."""
	if entry.processing_status in ("Ordered", "Cancelled"):
		lang = lang_of(entry)
		fresh = new_entry(sender, chat, customer, preserve_language=lang)
		frappe.db.get_value("AI Smart Order Entry", fresh.name, "name", for_update=True)
		fresh.reload()
		return fresh
	return entry


def invalidate(entry):
	entry.confirmation_reference = None
	entry.confirmation_expires = None
	entry.summary_snapshot = None
	if entry.processing_status == "Awaiting Confirmation":
		entry.processing_status = "Open"
	state = state_of(entry)
	state.pop("summary_sent_at", None)
	save_state(entry, state)


def _push_history(state, snapshot_fields=None):
	current_screen = state.get("screen") or "home"
	item = {
		"screen": current_screen,
		"selected_category": state.get("selected_category"),
		"category_page": state.get("category_page", 1),
		"search_query": state.get("search_query"),
		"search_results": state.get("search_results", []),
		"search_page": state.get("search_page", 1),
		"selected_product": state.get("selected_product"),
		"selected_qty": state.get("selected_qty", 1),
		"selected_uom": state.get("selected_uom"),
		"filters": dict(state.get("filters") or DEFAULT_FILTERS),
		"orders_filter": state.get("orders_filter", "all"),
		"orders_page": state.get("orders_page", 1),
		"selected_order": state.get("selected_order"),
		"invoices_page": state.get("invoices_page", 1),
		"selected_invoice": state.get("selected_invoice"),
		"support_category": state.get("support_category"),
	}
	if snapshot_fields:
		item.update(snapshot_fields)
	hist = state.get("history") or []
	if hist and hist[-1].get("screen") == item["screen"] and hist[-1].get("selected_category") == item["selected_category"] and hist[-1].get("selected_product") == item["selected_product"]:
		hist[-1] = item
	else:
		hist.append(item)
	state["history"] = hist[-12:]


def _pop_history(state):
	hist = state.get("history") or []
	if not hist:
		state["screen"] = "home"
		return
	prev = hist.pop()
	state["history"] = hist
	for k, v in prev.items():
		state[k] = v


def _customer_display_name(customer):
	if not customer:
		return None
	return frappe.db.get_value("Customer", customer, "customer_name") or customer


def _cart_summary_data(entry):
	lines = []
	subtotal = 0.0
	currency = "INR"
	for row in entry.items:
		if not row.item_code or not row.quantity:
			continue
		try:
			q = erp.quote(row.item_code, entry.customer, row.quantity, row.uom)
			rate = q["rate"]
			currency = q["currency"]
			uom = q["uom"]
		except frappe.ValidationError:
			rate = flt(row.rate or 0)
			uom = row.uom or "Nos"
		amt = flt(rate * flt(row.quantity), 2)
		row.rate = rate
		row.amount = amt
		subtotal += amt
		lines.append(
			{
				"item_code": row.item_code,
				"item_name": row.item_name or row.item_code,
				"quantity": flt(row.quantity),
				"uom": uom,
				"rate": rate,
				"amount": amt,
			}
		)
	return lines, flt(subtotal, 2), currency


# ---------- Screen Renderers ----------


def render_home(entry, sender, customer, edit=False, set_reply_kb=False):
	state = state_of(entry)
	lang = lang_of(entry)
	state["screen"] = "home"
	state["history"] = []
	state["awaiting_input"] = None
	save_state(entry, state)
	cname = _customer_display_name(customer)
	cart_count = len([r for r in entry.items if r.item_code and r.quantity]) if not entry.sales_order else 0
	return reply(
		msg.welcome(sender, customer, cname, lang=lang),
		kb.main_menu(customer, cart_count=cart_count, lang=lang),
		edit=edit,
		reply_keyboard=kb.reply_keyboard(lang) if set_reply_kb else None,
	)


def render_categories(entry, customer, edit=True):
	state = state_of(entry)
	lang = lang_of(entry)
	cats = erp.categories()
	state["screen"] = "categories"
	state["awaiting_input"] = None
	state["categories_map"] = {kb.short_id(c["name"], 8): c["name"] for c in cats}
	save_state(entry, state)
	return reply(msg.categories_message(cats, lang=lang), kb.categories_kb(cats, lang=lang), edit=edit)


def render_category_products(entry, customer, edit=True):
	state = state_of(entry)
	lang = lang_of(entry)
	category = state.get("selected_category")
	page = int(state.get("category_page") or 1)
	filters = state.get("filters") or DEFAULT_FILTERS
	data = erp.category_products(
		item_group=category,
		wood_type=filters.get("wood_type"),
		min_price=filters.get("min_price"),
		max_price=filters.get("max_price"),
		in_stock_only=bool(filters.get("in_stock")),
		sort_by=filters.get("sort_by"),
		customer=customer,
		page=page,
		page_size=5,
	)
	state["screen"] = "category_products"
	state["category_page"] = data["page"]
	state["awaiting_input"] = None
	state["options"] = [{"item_code": r["item_code"], "item_name": r["item_name"]} for r in data["items"]]
	state["product_hashes"] = {kb.short_id(r["item_code"], 12): r["item_code"] for r in data["items"]}
	save_state(entry, state)
	title = msg.t("products_title", lang, category=category or "All Products")
	cat_hash = kb.short_id(category or "all", 8)
	return reply(
		msg.products_page_message(title, data, lang=lang, filters=filters),
		kb.product_list_kb(data, category_hash=cat_hash, lang=lang, is_search=False),
		edit=edit,
	)


def render_search_results(entry, customer, edit=True, exact_match=True):
	state = state_of(entry)
	lang = lang_of(entry)
	codes = state.get("search_results") or []
	page = int(state.get("search_page") or 1)
	filters = state.get("filters") or DEFAULT_FILTERS
	data = erp.catalog_page_from_codes(
		codes, customer=customer, page=page, page_size=5, sort_by=filters.get("sort_by")
	)
	state["screen"] = "search_results"
	state["search_page"] = data["page"]
	state["awaiting_input"] = None
	state["options"] = [{"item_code": r["item_code"], "item_name": r["item_name"]} for r in data["items"]]
	state["product_hashes"] = {kb.short_id(r["item_code"], 12): r["item_code"] for r in data["items"]}
	save_state(entry, state)
	return reply(
		msg.products_page_message(
			msg.t("search_results_title", lang),
			data,
			lang=lang,
			filters=filters,
			exact_match=exact_match,
		),
		kb.product_list_kb(data, lang=lang, is_search=True),
		edit=edit,
	)


def render_product_detail(entry, customer, edit=True):
	state = state_of(entry)
	lang = lang_of(entry)
	code = state.get("selected_product")
	if not code:
		return render_categories(entry, customer, edit=edit)
	qty = flt(state.get("selected_qty") or 1)
	uom = state.get("selected_uom")
	try:
		detail = erp.product_detail(code, customer=customer, quantity=qty, uom=uom)
	except frappe.ValidationError, frappe.DoesNotExistError:
		return reply(msg.t("product_unavailable", lang), [kb.nav_row(lang)], edit=edit)
	state["screen"] = "product_detail"
	state["selected_qty"] = detail["quantity"]
	state["selected_uom"] = detail["uom"]
	state["awaiting_input"] = None
	state["options"] = [{"item_code": detail["item_code"], "item_name": detail["item_name"]}]
	save_state(entry, state)
	return reply(
		msg.product_detail_message(detail, lang=lang),
		kb.product_detail_kb(detail, customer=customer, lang=lang),
		edit=edit,
		photo=detail.get("image"),
	)


def render_filters(entry, customer, edit=True):
	state = state_of(entry)
	lang = lang_of(entry)
	state["screen"] = "filters"
	state["awaiting_input"] = None
	woods = erp.available_wood_types()
	state["wood_types_cache"] = woods
	save_state(entry, state)
	return reply(
		msg.filters_message(state.get("filters") or DEFAULT_FILTERS, lang=lang),
		kb.filters_kb(state.get("filters") or DEFAULT_FILTERS, woods, lang=lang),
		edit=edit,
	)


def render_cart(entry, customer, edit=True, notice=None):
	erp.require_customer(customer)
	state = state_of(entry)
	lang = lang_of(entry)
	state["screen"] = "cart"
	state["awaiting_input"] = None
	cart_lines, subtotal, currency = _cart_summary_data(entry)
	state["options"] = [{"item_code": r["item_code"], "item_name": r["item_name"]} for r in cart_lines]
	save_state(entry, state)
	body = msg.cart_message(cart_lines, subtotal, currency=currency, lang=lang)
	if notice:
		body = f"<i>{escape(notice)}</i>\n\n" + body
	return reply(body, kb.cart_kb(cart_lines, lang=lang), edit=edit)


def render_checkout_address(entry, customer, edit=True):
	erp.require_customer(customer)
	state = state_of(entry)
	lang = lang_of(entry)
	addresses = erp.customer_addresses(customer)
	checkout = state.get("checkout") or {}
	state["screen"] = "checkout_address"
	state["awaiting_input"] = None
	state["address_map"] = {kb.short_id(a["name"], 8): a["name"] for a in addresses}
	save_state(entry, state)
	return reply(
		msg.checkout_address_message(
			addresses,
			selected_name=checkout.get("shipping_address_name"),
			new_addr=checkout.get("new_address_text"),
			lang=lang,
		),
		kb.checkout_address_kb(addresses, lang=lang),
		edit=edit,
	)


def _date_choices():
	base = getdate(today())
	return [
		(str(add_days(base, offset)), msg.readable_date(add_days(base, offset)))
		for offset in (3, 7, 14, 30)
	]


def render_checkout_date(entry, customer, edit=True, prefix="chk:date:"):
	erp.require_customer(customer)
	state = state_of(entry)
	lang = lang_of(entry)
	state["screen"] = "pdf_date" if prefix == "pdf:date:" else "checkout_date"
	state["awaiting_input"] = None
	save_state(entry, state)
	return reply(
		msg.checkout_date_message(entry.requested_delivery_date, lang=lang),
		kb.checkout_date_kb(_date_choices(), prefix=prefix, lang=lang),
		edit=edit,
	)


def render_checkout_options(entry, customer, edit=True):
	erp.require_customer(customer)
	state = state_of(entry)
	lang = lang_of(entry)
	checkout = state.get("checkout") or {}
	checkout["delivery_date"] = str(entry.requested_delivery_date or "")
	checkout["po_reference"] = entry.customer_po_reference
	state["checkout"] = checkout
	state["screen"] = "checkout_options"
	state["awaiting_input"] = None
	save_state(entry, state)
	return reply(
		msg.checkout_options_message(checkout, lang=lang),
		kb.checkout_options_kb(lang=lang),
		edit=edit,
	)


def render_orders_list(entry, customer, edit=True):
	erp.require_customer(customer)
	state = state_of(entry)
	lang = lang_of(entry)
	status_filter = state.get("orders_filter") or "all"
	page = int(state.get("orders_page") or 1)
	data = erp.orders(customer, status_filter=status_filter, page=page, page_size=5)
	state["screen"] = "orders_list"
	state["orders_page"] = data["page"]
	state["awaiting_input"] = None
	state["order_hashes"] = {kb.short_id(r.name, 12): r.name for r in data["orders"]}
	save_state(entry, state)
	return reply(
		msg.orders_list_message(data, status_filter=status_filter, lang=lang),
		kb.orders_list_kb(data, status_filter=status_filter, lang=lang),
		edit=edit,
	)


def render_order_detail(entry, customer, order_name, show_items=False, edit=True):
	erp.require_customer(customer)
	lang = lang_of(entry)
	detail = erp.order_detail(customer, order_name)
	state = state_of(entry)
	state["screen"] = "order_detail"
	state["selected_order"] = order_name
	state["awaiting_input"] = None
	save_state(entry, state)
	return reply(
		msg.order_detail_message(detail, show_items=show_items, lang=lang),
		kb.order_detail_kb(detail, lang=lang),
		edit=edit,
	)


def render_order_tracking(entry, customer, order_name, edit=True):
	erp.require_customer(customer)
	lang = lang_of(entry)
	track = erp.order_tracking(customer, order_name)
	state = state_of(entry)
	state["screen"] = "order_tracking"
	state["selected_order"] = order_name
	state["awaiting_input"] = None
	save_state(entry, state)
	return reply(
		msg.order_tracking_message(track, lang=lang),
		kb.order_tracking_kb(order_name, lang=lang),
		edit=edit,
	)


def render_invoices_list(entry, customer, edit=True):
	erp.require_customer(customer)
	state = state_of(entry)
	lang = lang_of(entry)
	page = int(state.get("invoices_page") or 1)
	data = erp.invoices_page(customer, page=page, page_size=5)
	state["screen"] = "invoices_list"
	state["invoices_page"] = data["page"]
	state["awaiting_input"] = None
	state["invoice_hashes"] = {kb.short_id(r.name, 12): r.name for r in data["invoices"]}
	save_state(entry, state)
	return reply(
		msg.invoices_list_message(data, lang=lang),
		kb.invoices_list_kb(data, lang=lang),
		edit=edit,
	)


def render_invoice_detail(entry, customer, inv_name, edit=True):
	erp.require_customer(customer)
	lang = lang_of(entry)
	inv = erp.invoice_detail(customer, inv_name)
	state = state_of(entry)
	state["screen"] = "invoice_detail"
	state["selected_invoice"] = inv_name
	state["awaiting_input"] = None
	save_state(entry, state)
	return reply(
		msg.invoice_detail_message(inv, lang=lang),
		kb.invoice_detail_kb(inv_name, lang=lang),
		edit=edit,
	)


def render_outstanding(entry, customer, edit=True):
	erp.require_customer(customer)
	lang = lang_of(entry)
	summary = erp.outstanding_summary(customer)
	state = state_of(entry)
	state["screen"] = "outstanding"
	state["awaiting_input"] = None
	state["invoice_hashes"] = {kb.short_id(r.name, 12): r.name for r in summary["invoices"]}
	save_state(entry, state)
	return reply(
		msg.outstanding_message(summary, lang=lang),
		kb.outstanding_kb(summary["invoices"], lang=lang),
		edit=edit,
	)


def render_pdf_review(entry, customer, edit=True):
	erp.require_customer(customer)
	state = state_of(entry)
	lang = lang_of(entry)
	state["screen"] = "pdf_review"
	state["awaiting_input"] = None
	save_state(entry, state)
	quote_map = {}
	for row in entry.items:
		if row.item_code and row.item_code not in quote_map:
			try:
				quote_map[row.item_code] = erp.quote(row.item_code, customer, row.quantity or 1, row.uom)
			except frappe.ValidationError:
				pass
	pdf_meta = state.get("pdf_review") or {}
	return reply(
		msg.pdf_review_message(entry, pdf_meta, quote_map, lang=lang),
		kb.pdf_review_kb(entry.items, lang=lang),
		edit=edit,
	)


def render_account(entry, sender, customer, edit=True):
	state = state_of(entry)
	lang = lang_of(entry)
	state["screen"] = "account"
	state["awaiting_input"] = None
	save_state(entry, state)
	if not customer:
		return reply(
			msg.welcome(sender, None, lang=lang),
			[[kb.btn(msg.t("btn_settings", lang), "menu:settings")], kb.nav_row(lang, include_back=True)],
			edit=edit,
		)
	profile = erp.customer_profile(customer)
	return reply(msg.account_message(profile, lang=lang), kb.account_kb(lang=lang), edit=edit)


def render_settings(entry, edit=True, notice=None, set_reply_kb=False):
	state = state_of(entry)
	lang = lang_of(entry)
	state["screen"] = "settings"
	state["awaiting_input"] = None
	save_state(entry, state)
	body = f"<b>{msg.t('settings_title', lang)}</b>\n\n{msg.t('settings_prompt', lang)}"
	if notice:
		body = f"{notice}\n\n{body}"
	return reply(
		body,
		kb.settings_kb(lang),
		edit=edit,
		reply_keyboard=kb.reply_keyboard(lang) if set_reply_kb else None,
	)


def render_screen(entry, sender, customer, edit=True):
	screen = state_of(entry).get("screen") or "home"
	if screen == "categories":
		return render_categories(entry, customer, edit=edit)
	if screen == "category_products":
		return render_category_products(entry, customer, edit=edit)
	if screen == "search_results":
		return render_search_results(entry, customer, edit=edit)
	if screen == "product_detail":
		return render_product_detail(entry, customer, edit=edit)
	if screen == "filters":
		return render_filters(entry, customer, edit=edit)
	if screen == "cart":
		return render_cart(entry, customer, edit=edit)
	if screen == "checkout_address":
		return render_checkout_address(entry, customer, edit=edit)
	if screen == "checkout_date":
		return render_checkout_date(entry, customer, edit=edit)
	if screen == "checkout_options":
		return render_checkout_options(entry, customer, edit=edit)
	if screen == "orders_list":
		return render_orders_list(entry, customer, edit=edit)
	if screen == "order_detail" and state_of(entry).get("selected_order"):
		return render_order_detail(entry, customer, state_of(entry)["selected_order"], edit=edit)
	if screen == "order_tracking" and state_of(entry).get("selected_order"):
		return render_order_tracking(entry, customer, state_of(entry)["selected_order"], edit=edit)
	if screen == "invoices_list":
		return render_invoices_list(entry, customer, edit=edit)
	if screen == "invoice_detail" and state_of(entry).get("selected_invoice"):
		return render_invoice_detail(entry, customer, state_of(entry)["selected_invoice"], edit=edit)
	if screen == "outstanding":
		return render_outstanding(entry, customer, edit=edit)
	if screen == "pdf_review":
		return render_pdf_review(entry, customer, edit=edit)
	if screen == "account":
		return render_account(entry, sender, customer, edit=edit)
	if screen == "settings":
		return render_settings(entry, edit=edit)
	return render_home(entry, sender, customer, edit=edit)


# ---------- Legacy & AI Helpers ----------


def describe_options(entry, matches, customer, max_price=None, min_price=None, quantity=1, uom=None):
	"""Display matched products as selectable buttons and store them for contextual AI follow-up."""
	lang = lang_of(entry)
	codes = []
	for match in matches:
		code = match.get("name") or match.get("item_code")
		try:
			rate = erp.quote(code, customer, quantity, uom)
			if max_price and rate["rate"] > max_price:
				continue
			if min_price and rate["rate"] < min_price:
				continue
			codes.append(code)
		except frappe.ValidationError:
			if max_price or min_price:
				continue
			codes.append(code)
	state = state_of(entry)
	_push_history(state)
	state["search_results"] = codes
	state["search_page"] = 1
	save_state(entry, state)
	if not codes:
		return reply(
			msg.t("no_products", lang),
			[[kb.btn(msg.t("btn_browse", lang), "menu:browse", "primary"), kb.btn(msg.t("btn_new_search", lang), "menu:search")], kb.nav_row(lang)],
		)
	return render_search_results(entry, customer, edit=False, exact_match=True)


def apply_items(entry, request):
	state = state_of(entry)
	options = state.get("options", [])
	focus = state.get("focus")
	lang = lang_of(entry)
	for line in request.items:
		code = None
		target = None
		if line.option:
			if line.option > len(options):
				return reply(msg.t("missing_info", lang), [kb.nav_row(lang)])
			code = options[line.option - 1]["item_code"]
			if focus is not None and focus < len(entry.items):
				target = entry.items[focus]
		elif line.description:
			target = next(
				(
					r
					for r in entry.items
					if r.item_code and r.item_code.casefold() == line.description.casefold()
				),
				None,
			)
			if target:
				code = target.item_code
			else:
				matches = erp.find_products(line.description)
				if len(matches) == 1:
					code = matches[0].name
		elif focus is not None and focus < len(entry.items):
			target = entry.items[focus]
			code = target.item_code
		elif len(entry.items) == 1:
			target = entry.items[0]
			code = target.item_code
		if code and target is None:
			target = next(
				(r for r in entry.items if r.item_code == code and (not line.uom or r.uom == line.uom)), None
			)
		if line.action == "remove":
			if not target:
				return reply(msg.t("missing_info", lang), [kb.nav_row(lang)])
			entry.remove(target)
			continue
		existing = target is not None
		if target is None:
			target = entry.append(
				"items", {"original_product_description": line.description, "matching_status": "Unresolved"}
			)
		if code:
			product = erp.item(code)
			target.item_code = code
			target.item_name = product.item_name
			target.uom = line.uom or target.uom or product.stock_uom
			target.matching_status = "Matched"
		if line.quantity is not None:
			# A focused clarification sets the missing quantity, rather than adding twice.
			if existing and line.action == "add" and target.quantity and focus is None:
				target.quantity += line.quantity
			else:
				target.quantity = line.quantity
		if target.quantity and not 0 < target.quantity <= 10000:
			frappe.throw("Quantity must be between zero and 10,000.")
		if line.uom:
			target.uom = line.uom
		if line.requested_rate is not None:
			target.requested_rate = line.requested_rate
			target.has_requested_rate = 1
	state.pop("focus", None)
	if len(entry.items) > 20:
		frappe.throw("Please limit an order request to 20 product lines or contact sales.")
	save_state(entry, state)
	return None


def review(entry, edit=False):
	lang = lang_of(entry)
	for index, row in enumerate(entry.items):
		if not row.item_code:
			matches = erp.find_products(row.original_product_description)
			state = state_of(entry)
			state["focus"] = index
			state["pdf_match_index"] = index
			state["pdf_match_hashes"] = {
				kb.short_id(m.get("item_code") or m.get("name"), 10): m.get("item_code") or m.get("name")
				for m in matches[:8]
			}
			save_state(entry, state)
			if matches:
				return reply(
					f"Please select the matching product for: <b>{escape(row.original_product_description or '')}</b>",
					kb.pdf_match_options_kb(matches, lang=lang),
					edit=edit,
				)
			return reply(
				f"No matching product was found for <b>{escape(row.original_product_description or '')}</b>. "
				"Please search our catalogue or remove this line.",
				[
					[kb.btn(msg.t("btn_search", lang), "menu:search", "primary")],
					[kb.btn("Back to Cart", "menu:cart")],
				],
				edit=edit,
			)
		if not row.quantity or row.quantity <= 0:
			state = state_of(entry)
			state["focus"] = index
			state["awaiting_input"] = f"cart_qty:{index}"
			state["options"] = [{"item_code": row.item_code, "item_name": row.item_name}]
			save_state(entry, state)
			return reply(
				msg.t("enter_qty_prompt", lang, name=escape(row.item_name), code=escape(row.item_code), uom=escape(row.uom or "Nos")),
				kb.cancel_home_kb(lang),
				edit=edit,
			)
	if not entry.items:
		return render_cart(entry, entry.customer, edit=edit)
	if not entry.requested_delivery_date or getdate(entry.requested_delivery_date) < getdate(today()):
		return render_checkout_date(entry, entry.customer, edit=edit)

	doc = erp.preview(entry)
	entry.summary_snapshot = erp.snapshot(doc)
	entry.confirmation_reference = secrets.token_hex(8)
	state = state_of(entry)
	state["screen"] = "order_summary"
	state.pop("summary_sent_at", None)
	save_state(entry, state)
	entry.confirmation_expires = add_to_date(now_datetime(), minutes=30)
	entry.processing_status = "Awaiting Confirmation"
	snapshot = json.loads(entry.summary_snapshot)
	for row in doc.items:
		source = next((r for r in entry.items if r.item_code == row.item_code and r.uom == row.uom), None)
		if source:
			source.rate, source.amount = row.rate, row.amount

	return reply(
		msg.order_summary_message(doc, snapshot, entry.items, lang=lang),
		kb.order_summary_kb(entry.name, entry.confirmation_reference, lang=lang),
		edit=edit,
	)


def confirm(entry, reference=None, edit=False):
	lang = lang_of(entry)
	erp.require_customer(entry.customer)
	if entry.sales_order:
		erp.owned("Sales Order", entry.sales_order, entry.customer)
		so = erp.order_detail(entry.customer, entry.sales_order)
		return reply(
			msg.order_acknowledgement_message(
				entry.sales_order,
				so["grand_total"],
				so["currency"],
				so["delivery_date"],
				_customer_display_name(entry.customer),
				lang=lang,
			),
			kb.order_ack_kb(entry.sales_order, lang=lang),
			edit=edit,
		)
	if reference and reference != entry.confirmation_reference:
		return reply(msg.t("expired_button", lang), [[kb.btn(msg.t("btn_view_cart", lang), "menu:cart", "primary")], kb.nav_row(lang)], edit=edit)
	if entry.processing_status != "Awaiting Confirmation" or not entry.summary_snapshot:
		return reply(msg.t("expired_button", lang), [[kb.btn(msg.t("btn_view_cart", lang), "menu:cart", "primary")], kb.nav_row(lang)], edit=edit)
	if get_datetime(entry.confirmation_expires) < now_datetime():
		return review(entry, edit=edit)
	# Lock customer as well as conversation: serialises duplicate PO checks with other bot requests.
	identity = frappe.db.get_value(
		"Customer", entry.customer, ["custom_telegram_user_id", "disabled"], as_dict=True, for_update=True
	)
	if not identity or identity.disabled or identity.custom_telegram_user_id != entry.telegram_user_id:
		frappe.throw("Registration changed. Please send /start again.", frappe.PermissionError)
	doc = erp.preview(entry)
	if erp.snapshot(doc) != entry.summary_snapshot:
		result = review(entry, edit=edit)
		result["text"] = f"<i>{msg.t('price_changed_note', lang)}</i>\n\n" + result["text"]
		return result
	key = erp.po_key(entry.customer, entry.customer_po_reference)
	if key:
		existing = frappe.db.get_value("Sales Order", {"custom_commerce_po_key": key}, "name")
		if not existing:
			# Also detect POs entered manually before the bot was installed.
			previous = frappe.get_list(
				"Sales Order",
				filters={
					"customer": entry.customer,
					"company": doc.company,
					"docstatus": ["<", 2],
					"po_no": ["is", "set"],
				},
				fields=["name", "po_no"],
				limit_page_length=0,
			)
			existing = next((r.name for r in previous if erp.po_key(entry.customer, r.po_no) == key), None)
		if existing:
			return reply(
				f"PO reference already exists on <code>{escape(existing)}</code>. Please contact sales; another order was not created.",
				[kb.nav_row(lang)],
				edit=edit,
			)
	doc.custom_commerce_request = entry.name
	doc.custom_commerce_po_key = key
	doc.insert()  # Normal permissions, mandatory validation and hooks; never submit.
	if erp.snapshot(doc) != entry.summary_snapshot:
		# Roll back this insert at the caller; do not commit an unconfirmed changed transaction.
		frappe.throw("Calculated order changed during validation. Please request a fresh summary.")
	entry.sales_order = doc.name
	entry.processing_status = "Ordered"
	entry.confirmation_reference = None
	entry.processed_at = now_datetime()
	state = state_of(entry)
	state["screen"] = "order_ack"
	save_state(entry, state)
	return reply(
		msg.order_acknowledgement_message(
			doc.name,
			doc.rounded_total or doc.grand_total,
			doc.currency,
			doc.delivery_date,
			doc.customer_name or doc.customer,
			lang=lang,
		),
		kb.order_ack_kb(doc.name, lang=lang),
		edit=edit,
	)


# ---------- Callback Router ----------


def _resolve_doc_ref(raw_ref, hash_map):
	if raw_ref.startswith("h:"):
		return (hash_map or {}).get(raw_ref[2:])
	return raw_ref


def handle_callback(data, entry, sender, chat_id, customer):
	lang = lang_of(entry)
	state = state_of(entry)

	def _done(res, target_entry=None):
		active = target_entry or entry
		active.save()
		return res, active

	# 1. Order summary confirmation / modify / cancel (validated against exact entry & token)
	if data.startswith(("confirm:", "modify:", "cancel:")):
		parts = data.split(":")
		if len(parts) != 3:
			return _done(reply(msg.t("expired_button", lang), [[kb.btn(msg.t("btn_view_cart", lang), "menu:cart", "primary")], kb.nav_row(lang)], edit=True))
		action, target_name, token = parts
		if target_name != entry.name:
			if action == "confirm" and frappe.db.exists("AI Smart Order Entry", target_name):
				old = frappe.get_doc("AI Smart Order Entry", target_name)
				if old.telegram_user_id == str(sender) and old.customer == customer and old.sales_order:
					return _done(confirm(old, token, edit=True), old)
			return _done(reply(msg.t("expired_button", lang), [[kb.btn(msg.t("btn_view_cart", lang), "menu:cart", "primary")], kb.nav_row(lang)], edit=True))
		if action == "confirm":
			if entry.sales_order:
				return _done(confirm(entry, token, edit=True))
			if token != entry.confirmation_reference:
				return _done(reply(msg.t("expired_button", lang), [[kb.btn(msg.t("btn_view_cart", lang), "menu:cart", "primary")], kb.nav_row(lang)], edit=True))
			return _done(confirm(entry, token, edit=True))
		if entry.sales_order:
			return _done(reply(
				"This order request has already been created. Please use Customer Support for changes or cancellation.",
				kb.order_ack_kb(entry.sales_order, lang=lang),
				edit=True,
			))
		if token != entry.confirmation_reference:
			return _done(reply(msg.t("expired_button", lang), [[kb.btn(msg.t("btn_view_cart", lang), "menu:cart", "primary")], kb.nav_row(lang)], edit=True))
		if action == "cancel":
			invalidate(entry)
			entry.processing_status = "Cancelled"
			return _done(reply(msg.t("pending_cancelled", lang), [kb.nav_row(lang, include_back=False)], edit=True))
		invalidate(entry)
		return _done(render_cart(entry, customer, edit=True))

	# 2. Global navigation
	if data == "nav:home":
		return _done(render_home(entry, sender, customer, edit=True))
	if data == "nav:back":
		_pop_history(state)
		save_state(entry, state)
		return _done(render_screen(entry, sender, customer, edit=True))
	if data == "nav:refresh":
		return _done(render_screen(entry, sender, customer, edit=True))
	if data == "nav:cancel":
		state["awaiting_input"] = None
		_pop_history(state)
		save_state(entry, state)
		return _done(render_screen(entry, sender, customer, edit=True))

	# 3. Settings & Language
	if data.startswith("lang:"):
		chosen = data.split(":", 1)[1]
		if chosen not in msg.SUPPORTED_LANGUAGES:
			return _done(reply(msg.t("expired_button", lang), [kb.nav_row(lang)], edit=True))
		state["language"] = chosen
		save_state(entry, state)
		notice = msg.t("language_saved", chosen, lang_name=msg.LANGUAGE_NAMES[chosen])
		return _done(render_settings(entry, edit=True, notice=notice, set_reply_kb=True))

	# 4. Top-level menus (public vs customer-only enforced!)
	if data.startswith("menu:"):
		action = data[5:]
		if action == "home":
			return _done(render_home(entry, sender, customer, edit=True))
		if action == "account":
			_push_history(state)
			save_state(entry, state)
			return _done(render_account(entry, sender, customer, edit=True))
		if action == "settings":
			_push_history(state)
			save_state(entry, state)
			return _done(render_settings(entry, edit=True))
		if action == "browse":
			entry = _ensure_open_entry(entry, sender, chat_id, customer)
			state = state_of(entry)
			_push_history(state)
			save_state(entry, state)
			return _done(render_categories(entry, customer, edit=True), entry)
		if action == "search":
			_push_history(state)
			state["screen"] = "search_prompt"
			state["awaiting_input"] = "search_query"
			save_state(entry, state)
			return _done(reply(
				f"<b>{msg.t('search_title', lang)}</b>\n\n{msg.t('search_prompt', lang)}",
				kb.cancel_home_kb(lang),
				edit=True,
			))

		# Everything below requires a verified Furniture360 customer
		if not customer:
			return _done(reply(msg.t("auth_required", lang), [kb.nav_row(lang, include_back=True)], edit=True))

		if action == "order":
			entry = _ensure_open_entry(entry, sender, chat_id, customer)
			state = state_of(entry)
			_push_history(state)
			state["screen"] = "place_order"
			save_state(entry, state)
			return _done(reply(
				f"<b>{msg.t('place_order_title', lang)}</b>\n\n{msg.t('place_order_body', lang)}",
				kb.place_order_kb(lang),
				edit=True,
			), entry)
		if action == "cart":
			entry = _ensure_open_entry(entry, sender, chat_id, customer)
			state = state_of(entry)
			_push_history(state)
			save_state(entry, state)
			return _done(render_cart(entry, customer, edit=True), entry)
		if action == "orders":
			_push_history(state)
			state["orders_filter"] = "all"
			state["orders_page"] = 1
			save_state(entry, state)
			return _done(render_orders_list(entry, customer, edit=True))
		if action == "track":
			_push_history(state)
			state["orders_filter"] = "all"
			state["orders_page"] = 1
			save_state(entry, state)
			return _done(render_orders_list(entry, customer, edit=True))
		if action == "invoices":
			_push_history(state)
			state["invoices_page"] = 1
			save_state(entry, state)
			return _done(render_invoices_list(entry, customer, edit=True))
		if action == "balance":
			_push_history(state)
			save_state(entry, state)
			return _done(render_outstanding(entry, customer, edit=True))
		if action == "po":
			entry = _ensure_open_entry(entry, sender, chat_id, customer)
			state = state_of(entry)
			_push_history(state)
			state["screen"] = "po_prompt"
			state["awaiting_input"] = "po_pdf"
			save_state(entry, state)
			return _done(reply(
				f"<b>{msg.t('po_upload_title', lang)}</b>\n\n{msg.t('po_upload_prompt', lang)}",
				kb.cancel_home_kb(lang),
				edit=True,
			), entry)
		if action == "support":
			_push_history(state)
			state["screen"] = "support_menu"
			state["awaiting_input"] = None
			save_state(entry, state)
			return _done(reply(
				f"<b>{msg.t('support_title', lang)}</b>\n\n{msg.t('support_prompt', lang)}",
				kb.support_menu_kb(lang),
				edit=True,
			))

	# 5. Category browsing & pagination
	if data.startswith("cat:"):
		parts = data.split(":")
		if len(parts) != 3:
			return _done(reply(msg.t("expired_button", lang), [kb.nav_row(lang)], edit=True))
		cat_hash, pg = parts[1], int(parts[2])
		cat_map = state.get("categories_map") or {kb.short_id(c["name"], 8): c["name"] for c in erp.categories()}
		category = cat_map.get(cat_hash)
		if not category:
			return _done(render_categories(entry, customer, edit=True))
		if state.get("screen") != "category_products" or state.get("selected_category") != category:
			_push_history(state)
		state["selected_category"] = category
		state["category_page"] = pg
		save_state(entry, state)
		return _done(render_category_products(entry, customer, edit=True))

	# 6. Search pagination
	if data.startswith("spage:"):
		pg = int(data.split(":", 1)[1])
		state["search_page"] = pg
		save_state(entry, state)
		return _done(render_search_results(entry, customer, edit=True))

	# 7. Product filters
	if data.startswith("flt:"):
		sub = data[4:]
		filters = dict(state.get("filters") or DEFAULT_FILTERS)
		if sub == "open":
			_push_history(state)
			save_state(entry, state)
			return _done(render_filters(entry, customer, edit=True))
		if sub == "clear":
			filters = dict(DEFAULT_FILTERS)
			state["filters"] = filters
			save_state(entry, state)
			return _done(render_filters(entry, customer, edit=True))
		if sub == "stock":
			filters["in_stock"] = not bool(filters.get("in_stock"))
			state["filters"] = filters
			save_state(entry, state)
			return _done(render_filters(entry, customer, edit=True))
		if sub.startswith("wood:"):
			idx = int(sub.split(":", 1)[1])
			woods = state.get("wood_types_cache") or erp.available_wood_types()
			if 0 <= idx < len(woods):
				chosen = woods[idx]
				filters["wood_type"] = None if filters.get("wood_type") == chosen else chosen
			state["filters"] = filters
			save_state(entry, state)
			return _done(render_filters(entry, customer, edit=True))
		if sub.startswith("price:"):
			idx = int(sub.split(":", 1)[1])
			if 0 <= idx < len(kb.PRICE_RANGES):
				_, lo, hi = kb.PRICE_RANGES[idx]
				if filters.get("min_price") == lo and filters.get("max_price") == hi:
					filters["min_price"] = None
					filters["max_price"] = None
				else:
					filters["min_price"] = lo
					filters["max_price"] = hi
			state["filters"] = filters
			save_state(entry, state)
			return _done(render_filters(entry, customer, edit=True))
		if sub.startswith("sort:"):
			mode = sub.split(":", 1)[1]
			target_sort = "price_asc" if mode == "asc" else "price_desc"
			filters["sort_by"] = None if filters.get("sort_by") == target_sort else target_sort
			state["filters"] = filters
			save_state(entry, state)
			return _done(render_filters(entry, customer, edit=True))
		if sub == "apply":
			_pop_history(state)
			state["filters"] = filters
			state["category_page"] = 1
			state["search_page"] = 1
			save_state(entry, state)
			if state.get("screen") == "search_results":
				return _done(render_search_results(entry, customer, edit=True))
			if state.get("selected_category"):
				return _done(render_category_products(entry, customer, edit=True))
			return _done(render_categories(entry, customer, edit=True))

	# 8. Product selection & details
	if data.startswith(("prd:", "prdh:")):
		code = state.get("product_hashes", {}).get(data[5:]) if data.startswith("prdh:") else data[4:]
		if not code:
			return _done(reply(msg.t("expired_button", lang), [kb.nav_row(lang)], edit=True))
		_push_history(state)
		state["selected_product"] = code
		state["selected_qty"] = 1
		state["selected_uom"] = None
		save_state(entry, state)
		return _done(render_product_detail(entry, customer, edit=True))

	if data.startswith("qty:"):
		sub = data[4:]
		code = state.get("selected_product")
		if not code:
			return _done(reply(msg.t("expired_button", lang), [kb.nav_row(lang)], edit=True))
		qty = flt(state.get("selected_qty") or 1)
		if sub == "inc":
			state["selected_qty"] = min(10000.0, qty + 1)
			save_state(entry, state)
			return _done(render_product_detail(entry, customer, edit=True))
		if sub == "dec":
			state["selected_qty"] = max(1.0, qty - 1)
			save_state(entry, state)
			return _done(render_product_detail(entry, customer, edit=True))
		if sub == "uom":
			detail = erp.product_detail(code, customer=customer, quantity=qty, uom=state.get("selected_uom"))
			uoms = detail["supported_uoms"]
			if uoms:
				idx = (uoms.index(detail["uom"]) + 1) % len(uoms) if detail["uom"] in uoms else 0
				state["selected_uom"] = uoms[idx]
			save_state(entry, state)
			return _done(render_product_detail(entry, customer, edit=True))
		if sub == "set":
			detail = erp.product_detail(code, customer=customer, quantity=qty, uom=state.get("selected_uom"))
			state["awaiting_input"] = "product_qty"
			save_state(entry, state)
			return _done(reply(
				msg.t("enter_qty_prompt", lang, name=escape(detail["item_name"]), code=escape(code), uom=escape(detail["uom"])),
				kb.cancel_home_kb(lang),
				edit=True,
			))
		if sub == "add":
			erp.require_customer(customer)
			entry = _ensure_open_entry(entry, sender, chat_id, customer)
			invalidate(entry)
			detail = erp.product_detail(code, customer=customer, quantity=qty, uom=state.get("selected_uom"))
			existing_row = next(
				(r for r in entry.items if r.item_code == code and (r.uom or detail["uom"]) == detail["uom"]),
				None,
			)
			if existing_row:
				new_qty = flt(existing_row.quantity) + flt(detail["quantity"])
				if new_qty > 10000:
					return _done(reply(msg.t("invalid_qty", lang), [kb.nav_row(lang)], edit=True), entry)
				existing_row.quantity = new_qty
			else:
				if len(entry.items) >= 20:
					return _done(reply("Please limit a cart to 20 product lines or contact sales.", [kb.nav_row(lang)], edit=True), entry)
				entry.append(
					"items",
					{
						"original_product_description": detail["item_name"],
						"item_code": code,
						"item_name": detail["item_name"],
						"quantity": detail["quantity"],
						"uom": detail["uom"],
						"rate": detail["rate"] or 0,
						"amount": detail["amount"] or 0,
						"matching_status": "Matched",
					},
				)
			notice = msg.t(
				"added_to_cart",
				lang,
				qty=msg.qty_str(detail["quantity"]),
				uom=escape(detail["uom"]),
				name=escape(detail["item_name"]),
			)
			return _done(render_cart(entry, customer, edit=True, notice=notice), entry)

	# 9. Cart operations
	if data.startswith("cart:"):
		erp.require_customer(customer)
		sub = data[5:]
		if sub == "clr":
			return _done(reply(
				f"<b>{msg.t('cart_title', lang)}</b>\n\n{msg.t('clear_cart_confirm', lang)}",
				kb.clear_cart_confirm_kb(lang),
				edit=True,
			))
		if sub == "clr_yes":
			invalidate(entry)
			entry.set("items", [])
			return _done(render_cart(entry, customer, edit=True, notice=msg.t("cart_cleared", lang)))
		if sub == "checkout":
			if not entry.items:
				return _done(render_cart(entry, customer, edit=True))
			_push_history(state)
			save_state(entry, state)
			return _done(render_checkout_address(entry, customer, edit=True))
		parts = sub.split(":")
		if len(parts) == 2 and parts[1].isdigit():
			action, idx = parts[0], int(parts[1])
			if idx < 0 or idx >= len(entry.items):
				return _done(reply(msg.t("expired_button", lang), [[kb.btn(msg.t("btn_view_cart", lang), "menu:cart", "primary")]], edit=True))
			row = entry.items[idx]
			if action == "inc":
				invalidate(entry)
				row.quantity = min(10000.0, flt(row.quantity) + 1)
				return _done(render_cart(entry, customer, edit=True))
			if action == "dec":
				invalidate(entry)
				if flt(row.quantity) <= 1:
					entry.remove(row)
				else:
					row.quantity = flt(row.quantity) - 1
				return _done(render_cart(entry, customer, edit=True))
			if action == "rm":
				invalidate(entry)
				entry.remove(row)
				return _done(render_cart(entry, customer, edit=True))
			if action == "qty":
				state["awaiting_input"] = f"cart_qty:{idx}"
				save_state(entry, state)
				return _done(reply(
					msg.t("enter_qty_prompt", lang, name=escape(row.item_name or row.item_code), code=escape(row.item_code), uom=escape(row.uom or "Nos")),
					kb.cancel_home_kb(lang),
					edit=True,
				))

	# 10. Checkout flow
	if data.startswith("chk:"):
		erp.require_customer(customer)
		sub = data[4:]
		if sub == "start":
			_push_history(state)
			save_state(entry, state)
			return _done(render_checkout_address(entry, customer, edit=True))
		if sub.startswith("addr:"):
			addr_hash = sub.split(":", 1)[1]
			addr_name = (state.get("address_map") or {}).get(addr_hash)
			if not addr_name:
				return _done(render_checkout_address(entry, customer, edit=True))
			erp.verify_customer_address(customer, addr_name)
			addr_obj = next((a for a in erp.customer_addresses(customer) if a["name"] == addr_name), None)
			checkout = state.get("checkout") or {}
			checkout["shipping_address_name"] = addr_name
			checkout["shipping_address_display"] = addr_obj["display"] if addr_obj else addr_name
			checkout.pop("new_address_text", None)
			state["checkout"] = checkout
			_push_history(state)
			save_state(entry, state)
			return _done(render_checkout_date(entry, customer, edit=True))
		if sub == "addr_new":
			state["awaiting_input"] = "checkout_new_addr"
			save_state(entry, state)
			return _done(reply(
				f"<b>{msg.t('checkout_addr_title', lang)}</b>\n\n{msg.t('checkout_new_addr_prompt', lang)}",
				kb.cancel_home_kb(lang),
				edit=True,
			))
		if sub.startswith("date:"):
			raw_d = sub.split(":", 1)[1]
			parsed = datetime.strptime(raw_d, "%Y%m%d").date()
			if parsed < getdate(today()):
				return _done(reply(msg.t("past_date", lang), kb.checkout_date_kb(_date_choices(), lang=lang), edit=True))
			invalidate(entry)
			entry.requested_delivery_date = str(parsed)
			_push_history(state_of(entry))
			save_state(entry, state_of(entry))
			return _done(render_checkout_options(entry, customer, edit=True))
		if sub == "date_custom":
			state["awaiting_input"] = "checkout_date"
			save_state(entry, state)
			return _done(reply(msg.t("checkout_date_prompt", lang), kb.cancel_home_kb(lang), edit=True))
		if sub == "po":
			state["awaiting_input"] = "checkout_po"
			save_state(entry, state)
			return _done(reply(msg.t("enter_po_prompt", lang), kb.cancel_home_kb(lang), edit=True))
		if sub == "instr":
			state["awaiting_input"] = "checkout_instr"
			save_state(entry, state)
			return _done(reply(msg.t("enter_instr_prompt", lang), kb.cancel_home_kb(lang), edit=True))
		if sub == "review":
			return _done(review(entry, edit=True))

	# 11. My Orders & Order Tracking
	if data.startswith("orders:"):
		erp.require_customer(customer)
		sub = data[7:]
		if sub.startswith("flt:"):
			state["orders_filter"] = sub.split(":", 1)[1]
			state["orders_page"] = 1
			save_state(entry, state)
			return _done(render_orders_list(entry, customer, edit=True))
		if sub.startswith("pg:"):
			state["orders_page"] = int(sub.split(":", 1)[1])
			save_state(entry, state)
			return _done(render_orders_list(entry, customer, edit=True))
		if sub.startswith(("view:", "items:", "track:", "repeat:", "cancel_req:")):
			op, ref = sub.split(":", 1)
			order_name = _resolve_doc_ref(ref, state.get("order_hashes"))
			if not order_name:
				return _done(render_orders_list(entry, customer, edit=True))
			if op == "view":
				_push_history(state)
				save_state(entry, state)
				return _done(render_order_detail(entry, customer, order_name, show_items=False, edit=True))
			if op == "items":
				return _done(render_order_detail(entry, customer, order_name, show_items=True, edit=True))
			if op == "track":
				_push_history(state)
				save_state(entry, state)
				return _done(render_order_tracking(entry, customer, order_name, edit=True))
			if op == "repeat":
				entry = _ensure_open_entry(entry, sender, chat_id, customer)
				invalidate(entry)
				eligible, skipped = erp.repeat_order_items(customer, order_name)
				if not eligible:
					return _done(reply(msg.t("product_unavailable", lang), [kb.nav_row(lang)], edit=True), entry)
				entry.set("items", [])
				for r in eligible[:20]:
					entry.append(
						"items",
						{
							"original_product_description": r["item_name"],
							"item_code": r["item_code"],
							"item_name": r["item_name"],
							"quantity": r["quantity"],
							"uom": r["uom"],
							"matching_status": "Matched",
						},
					)
				note = f"Copied {len(eligible[:20])} item(s) from {order_name} with current pricing."
				if skipped:
					note += f" Skipped unavailable: {', '.join(skipped)}."
				return _done(render_cart(entry, customer, edit=True, notice=note), entry)
			if op == "cancel_req":
				erp.owned("Sales Order", order_name, customer)
				state = state_of(entry)
				_push_history(state)
				state["support_category"] = "Cancellation Request"
				state["support_reference"] = order_name
				state["awaiting_input"] = "support_details"
				save_state(entry, state)
				return _done(reply(
					f"<b>Cancellation Request for <code>{escape(order_name)}</code></b>\n\n"
					"Please type the reason for your cancellation request. Our sales team will review it.",
					kb.cancel_home_kb(lang),
					edit=True,
				))

	# 12. Invoices & PDF download
	if data.startswith("inv:"):
		erp.require_customer(customer)
		sub = data[4:]
		if sub.startswith("pg:"):
			state["invoices_page"] = int(sub.split(":", 1)[1])
			save_state(entry, state)
			return _done(render_invoices_list(entry, customer, edit=True))
		if sub.startswith("view:"):
			inv_name = _resolve_doc_ref(sub[5:], state.get("invoice_hashes"))
			if not inv_name:
				return _done(render_invoices_list(entry, customer, edit=True))
			_push_history(state)
			save_state(entry, state)
			return _done(render_invoice_detail(entry, customer, inv_name, edit=True))
		if sub.startswith("pdf:"):
			inv_name = _resolve_doc_ref(sub[4:], state.get("invoice_hashes"))
			if not inv_name:
				return _done(render_invoices_list(entry, customer, edit=True))
			erp.owned("Sales Invoice", inv_name, customer, submitted=True)
			return _done(reply(
				f"Invoice PDF: <code>{escape(inv_name)}</code>",
				kb.invoice_detail_kb(inv_name, lang=lang),
				document_pdf={"name": inv_name, "caption": f"Furniture360 Invoice {inv_name}"},
			))

	# 13. Customer Support
	if data.startswith("sup:"):
		erp.require_customer(customer)
		sub = data[4:]
		if sub.startswith("cat:"):
			idx = int(sub.split(":", 1)[1])
			if not 0 <= idx < len(kb.SUPPORT_CATEGORIES):
				return _done(reply(msg.t("expired_button", lang), [kb.nav_row(lang)], edit=True))
			cat = kb.SUPPORT_CATEGORIES[idx]
			state["support_category"] = cat
			state["support_reference"] = None
			if cat in ("Delivery Enquiry", "Damaged Product", "Cancellation Request"):
				refs = [r.name for r in erp.orders(customer, page=1, page_size=6)["orders"]]
				if refs:
					state["support_ref_hashes"] = {kb.short_id(r, 12): r for r in refs}
					save_state(entry, state)
					return _done(reply(
						f"<b>{escape(cat)}</b>\n\n{msg.t('support_ref_prompt', lang)}",
						kb.support_ref_kb(refs, lang=lang),
						edit=True,
					))
			elif cat == "Billing Enquiry":
				refs = [r.name for r in erp.invoices(customer)[:6]]
				if refs:
					state["support_ref_hashes"] = {kb.short_id(r, 12): r for r in refs}
					save_state(entry, state)
					return _done(reply(
						f"<b>{escape(cat)}</b>\n\n{msg.t('support_ref_prompt', lang)}",
						kb.support_ref_kb(refs, lang=lang),
						edit=True,
					))
			state["awaiting_input"] = "support_details"
			save_state(entry, state)
			return _done(reply(
				msg.t("support_details_prompt", lang, category=escape(cat)),
				kb.cancel_home_kb(lang),
				edit=True,
			))
		if sub.startswith("ref:"):
			ref = _resolve_doc_ref(sub[4:], state.get("support_ref_hashes"))
			state["support_reference"] = ref
			state["awaiting_input"] = "support_details"
			save_state(entry, state)
			cat = state.get("support_category") or "Other Enquiry"
			return _done(reply(
				f"Reference: <code>{escape(ref or '')}</code>\n\n" + msg.t("support_details_prompt", lang, category=escape(cat)),
				kb.cancel_home_kb(lang),
				edit=True,
			))
		if sub == "skip":
			state["support_reference"] = None
			state["awaiting_input"] = "support_details"
			save_state(entry, state)
			cat = state.get("support_category") or "Other Enquiry"
			return _done(reply(
				msg.t("support_details_prompt", lang, category=escape(cat)),
				kb.cancel_home_kb(lang),
				edit=True,
			))

	# 14. PDF PO review & corrections
	if data.startswith("pdf:"):
		erp.require_customer(customer)
		sub = data[4:]
		if sub == "back":
			return _done(render_pdf_review(entry, customer, edit=True))
		if sub == "cancel":
			invalidate(entry)
			entry.set("items", [])
			entry.customer_po_reference = None
			entry.requested_delivery_date = None
			return _done(render_home(entry, sender, customer, edit=True))
		if sub == "add_cart":
			entry.set("items", [r for r in entry.items if r.item_code and r.quantity])
			return _done(render_cart(entry, customer, edit=True, notice="Purchase Order items added to your cart."))
		if sub == "review":
			return _done(review(entry, edit=True))
		if sub == "date":
			return _done(render_checkout_date(entry, customer, edit=True, prefix="pdf:date:"))
		if sub == "date_custom":
			state["awaiting_input"] = "pdf_date"
			save_state(entry, state)
			return _done(reply(msg.t("checkout_date_prompt", lang), kb.cancel_home_kb(lang), edit=True))
		if sub.startswith("date:"):
			parsed = datetime.strptime(sub.split(":", 1)[1], "%Y%m%d").date()
			if parsed < getdate(today()):
				return _done(reply(msg.t("past_date", lang), kb.checkout_date_kb(_date_choices(), prefix="pdf:date:", lang=lang), edit=True))
			entry.requested_delivery_date = str(parsed)
			return _done(render_pdf_review(entry, customer, edit=True))
		if sub == "qty_menu":
			return _done(reply("Select an item to change its quantity:", kb.pdf_item_picker_kb(entry.items, mode="qty", lang=lang), edit=True))
		if sub == "rm_menu":
			return _done(reply("Select an item to remove:", kb.pdf_item_picker_kb(entry.items, mode="rm", lang=lang), edit=True))
		if sub.startswith("qty:"):
			idx = int(sub.split(":", 1)[1])
			if 0 <= idx < len(entry.items):
				row = entry.items[idx]
				state["awaiting_input"] = f"pdf_qty:{idx}"
				save_state(entry, state)
				return _done(reply(
					msg.t("enter_qty_prompt", lang, name=escape(row.item_name or row.original_product_description or "Item"), code=escape(row.item_code or "N/A"), uom=escape(row.uom or "Nos")),
					kb.cancel_home_kb(lang),
					edit=True,
				))
		if sub.startswith("rm:"):
			idx = int(sub.split(":", 1)[1])
			if 0 <= idx < len(entry.items):
				entry.remove(entry.items[idx])
			return _done(render_pdf_review(entry, customer, edit=True))
		if sub.startswith("match:"):
			idx = int(sub.split(":", 1)[1])
			if 0 <= idx < len(entry.items):
				row = entry.items[idx]
				matches = erp.find_products(row.original_product_description or "", limit=8)
				state["pdf_match_index"] = idx
				state["pdf_match_hashes"] = {
					kb.short_id(m.get("item_code") or m.get("name"), 10): m.get("item_code") or m.get("name")
					for m in matches
				}
				save_state(entry, state)
				if not matches:
					return _done(reply(
						f"No automatic match found for <b>{escape(row.original_product_description or '')}</b>. "
						"You may remove this line or add the correct item from Browse Products.",
						[[kb.btn("Back to PO Review", "pdf:back", "primary")]],
						edit=True,
					))
				return _done(reply(
					f"Select matching product for <b>{escape(row.original_product_description or '')}</b>:",
					kb.pdf_match_options_kb(matches, lang=lang),
					edit=True,
				))
		if sub.startswith(("pick:", "pickh:")):
			code = state.get("pdf_match_hashes", {}).get(sub[6:]) if sub.startswith("pickh:") else sub[5:]
			idx = state.get("pdf_match_index")
			if code and idx is not None and 0 <= idx < len(entry.items):
				product = erp.item(code)
				row = entry.items[idx]
				row.item_code = product.name
				row.item_name = product.item_name
				row.uom = row.uom or product.stock_uom
				row.matching_status = "Matched"
				if not row.quantity:
					row.quantity = 1
			return _done(render_pdf_review(entry, customer, edit=True))

	return _done(reply(msg.t("expired_button", lang), [kb.nav_row(lang)], edit=True))


# ---------- Input & Natural Language Processing ----------


def _parse_date_text(text):
	raw = (text or "").strip()
	for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
		try:
			return datetime.strptime(raw, fmt).date()
		except ValueError:
			continue
	return None


def _parse_qty_text(text):
	cleaned = (text or "").strip().replace(",", "")
	if not re.fullmatch(r"\d+(\.\d+)?", cleaned):
		return None
	val = float(cleaned)
	if not 0 < val <= 10000:
		return None
	return val


def _is_simple_search_query(text):
	"""True for exact item codes or short ASCII product lookups that don't need Gemini."""
	s = (text or "").strip()
	if not s:
		return False
	if re.fullmatch(r"[A-Za-z0-9_-]{3,30}", s):
		return True
	lowered = s.casefold()
	nl_cues = ("below", "under", "above", "over", "between", "rs", "inr", "₹", "for ", "venum", "kattil", "chair?", "show ", "last time", "previous")
	if any(cue in lowered for cue in nl_cues) or not s.isascii():
		return False
	return len(s.split()) <= 3


def _handle_search_text(text, entry, customer):
	state = state_of(entry)
	lang = lang_of(entry)
	filters = state.get("filters") or DEFAULT_FILTERS
	if _is_simple_search_query(text):
		rows, exact = erp.search_catalog(
			query=text,
			wood_type=filters.get("wood_type"),
			min_price=filters.get("min_price"),
			max_price=filters.get("max_price"),
			in_stock_only=bool(filters.get("in_stock")),
			sort_by=filters.get("sort_by"),
			customer=customer,
			limit=30,
		)
		state["search_query"] = text
		state["search_results"] = [r.get("item_code") or r.get("name") for r in rows]
		state["search_page"] = 1
		state["awaiting_input"] = None
		save_state(entry, state)
		return render_search_results(entry, customer, edit=False, exact_match=exact)

	req = ai_order.extract(text, {"language": lang, "screen": "search"})
	q = req.query or (req.items[0].description if req.items else "") or text
	rows, exact = erp.search_catalog(
		query=q,
		wood_type=filters.get("wood_type"),
		min_price=req.min_price if req.min_price is not None else filters.get("min_price"),
		max_price=req.max_price if req.max_price is not None else filters.get("max_price"),
		in_stock_only=bool(filters.get("in_stock")),
		sort_by=filters.get("sort_by"),
		customer=customer,
		limit=30,
	)
	state["search_query"] = q
	state["search_results"] = [r.get("item_code") or r.get("name") for r in rows]
	state["search_page"] = 1
	state["awaiting_input"] = None
	save_state(entry, state)
	return render_search_results(entry, customer, edit=False, exact_match=exact)


def _handle_awaiting_input(awaiting, text, entry, sender, customer, event_name):
	lang = lang_of(entry)
	state = state_of(entry)

	if awaiting == "search_query":
		return _handle_search_text(text, entry, customer)

	if awaiting == "product_qty":
		qty = _parse_qty_text(text)
		if qty is None:
			return reply(msg.t("invalid_qty", lang), kb.cancel_home_kb(lang))
		state["selected_qty"] = qty
		state["awaiting_input"] = None
		save_state(entry, state)
		return render_product_detail(entry, customer, edit=False)

	if awaiting.startswith(("cart_qty:", "pdf_qty:")):
		is_pdf = awaiting.startswith("pdf_qty:")
		idx = int(awaiting.split(":", 1)[1])
		qty = _parse_qty_text(text)
		if qty is None:
			return reply(msg.t("invalid_qty", lang), kb.cancel_home_kb(lang))
		if 0 <= idx < len(entry.items):
			invalidate(entry)
			entry.items[idx].quantity = qty
		state = state_of(entry)
		state["awaiting_input"] = None
		save_state(entry, state)
		return render_pdf_review(entry, customer, edit=False) if is_pdf else render_cart(entry, customer, edit=False)

	if awaiting in ("checkout_date", "pdf_date"):
		parsed = _parse_date_text(text)
		if parsed is None:
			req = ai_order.extract(text, {"language": lang, "screen": awaiting})
			parsed = req.delivery_date
		if not parsed:
			return reply(msg.t("invalid_date", lang), kb.cancel_home_kb(lang))
		if parsed < getdate(today()):
			return reply(msg.t("past_date", lang), kb.cancel_home_kb(lang))
		invalidate(entry)
		entry.requested_delivery_date = str(parsed)
		state = state_of(entry)
		state["awaiting_input"] = None
		save_state(entry, state)
		if awaiting == "pdf_date":
			return render_pdf_review(entry, customer, edit=False)
		return render_checkout_options(entry, customer, edit=False)

	if awaiting == "checkout_po":
		invalidate(entry)
		entry.customer_po_reference = text.strip()[:140]
		state = state_of(entry)
		state["awaiting_input"] = None
		save_state(entry, state)
		return render_checkout_options(entry, customer, edit=False)

	if awaiting == "checkout_instr":
		invalidate(entry)
		checkout = state.get("checkout") or {}
		checkout["instructions"] = text.strip()[:1000]
		state["checkout"] = checkout
		state["awaiting_input"] = None
		save_state(entry, state)
		return render_checkout_options(entry, customer, edit=False)

	if awaiting == "checkout_new_addr":
		cleaned = " ".join(text.split())
		if len(cleaned) < 15 or not re.search(r"\b\d{6}\b", cleaned):
			return reply(msg.t("invalid_address", lang), kb.cancel_home_kb(lang))
		checkout = state.get("checkout") or {}
		checkout.pop("shipping_address_name", None)
		checkout["shipping_address_display"] = cleaned
		checkout["new_address_text"] = cleaned
		state["checkout"] = checkout
		state["awaiting_input"] = None
		save_state(entry, state)
		return render_checkout_date(entry, customer, edit=False)

	if awaiting == "support_details":
		erp.require_customer(customer)
		category = state.get("support_category") or "Other Enquiry"
		ref = state.get("support_reference")
		issue_id = erp.support_record(customer, category, text.strip(), ref, event_name)
		state["awaiting_input"] = None
		state["support_reference"] = None
		save_state(entry, state)
		return reply(
			msg.t("support_created", lang, issue=escape(issue_id)),
			[kb.nav_row(lang, include_back=False)],
		)

	return None


def _names_match(doc_customer, customer_id, customer_name):
	if not doc_customer:
		return True
	norm_doc = re.sub(r"\W+", " ", doc_customer.casefold()).strip()
	for target in (customer_id, customer_name):
		if not target:
			continue
		norm_target = re.sub(r"\W+", " ", target.casefold()).strip()
		if norm_doc == norm_target or norm_doc in norm_target or norm_target in norm_doc:
			return True
	return False


def handle_pdf_document(entry, event, pdf_bytes, file_url, customer):
	"""Process an uploaded PDF Purchase Order using Gemini and unified cart review."""
	erp.require_customer(customer)
	lang = lang_of(entry)
	entry = _ensure_open_entry(entry, event.telegram_user_id, event.telegram_chat_id, customer)
	invalidate(entry)
	state = state_of(entry)
	context = {"language": lang, "screen": state.get("screen")}
	request = ai_order.extract_pdf(pdf_bytes, context)
	entry.input_type = "PDF"
	entry.attachment = file_url
	entry.telegram_update_id = str(event.update_id)
	entry.extracted_information = request.model_dump_json()

	cust_name = _customer_display_name(customer)
	mismatch = bool(request.document_customer and not _names_match(request.document_customer, customer, cust_name))
	if request.po_reference:
		entry.customer_po_reference = request.po_reference[:140]
	if request.delivery_date and request.delivery_date >= getdate(today()):
		entry.requested_delivery_date = str(request.delivery_date)
	if request.instructions:
		checkout = state.get("checkout") or {}
		checkout["instructions"] = request.instructions[:1000]
		state["checkout"] = checkout

	entry.set("items", [])
	for line in request.items[:20]:
		matches = erp.find_products(line.description, limit=5) if line.description else []
		matched_code = matches[0].name if len(matches) == 1 else None
		if matched_code:
			prod = erp.item(matched_code)
			entry.append(
				"items",
				{
					"original_product_description": line.description,
					"item_code": prod.name,
					"item_name": prod.item_name,
					"quantity": line.quantity or 1,
					"uom": line.uom or prod.stock_uom,
					"requested_rate": line.requested_rate or 0,
					"has_requested_rate": 1 if line.requested_rate is not None else 0,
					"matching_status": "Matched",
				},
			)
		else:
			entry.append(
				"items",
				{
					"original_product_description": line.description,
					"quantity": line.quantity or 1,
					"uom": line.uom,
					"requested_rate": line.requested_rate or 0,
					"has_requested_rate": 1 if line.requested_rate is not None else 0,
					"matching_status": "Unresolved",
				},
			)

	state["pdf_review"] = {
		"po_date": str(request.po_date) if request.po_date else None,
		"document_customer": request.document_customer,
		"customer_mismatch": mismatch,
	}
	save_state(entry, state)
	entry.save()
	return render_pdf_review(entry, customer, edit=False), entry


def _persistent_button_action(text):
	cleaned = (text or "").strip().casefold()
	for lang in msg.SUPPORTED_LANGUAGES:
		if cleaned == msg.t("btn_main_menu", lang).casefold():
			return "home"
		if cleaned == msg.t("btn_cart", lang).casefold():
			return "cart"
		if cleaned == msg.t("btn_help", lang).casefold():
			return "help"
	return None


def handle(event, pdf_payload=None):
	update = json.loads(event.payload)
	callback = update.get("callback_query")
	message = (callback or {}).get("message") or update.get("message") or {}
	sender = (callback or message).get("from", {}).get("id")
	chat = message.get("chat", {})
	if not sender or chat.get("type") != "private" or chat.get("id") != sender:
		return reply(msg.t("private_chat_only", "en"))

	customer = erp.verified_customer(sender)
	text = message.get("text") or message.get("caption") or ""
	if not text and not callback and not pdf_payload:
		return reply("Please send a text message with your request or upload a PDF Purchase Order.")

	entry = current_entry(sender, chat["id"], customer)
	frappe.db.get_value("AI Smart Order Entry", entry.name, "name", for_update=True)
	entry.reload()
	event.entry = entry.name
	lang = lang_of(entry)

	# 1. Callback query
	if callback:
		result, active_entry = handle_callback(callback.get("data", ""), entry, sender, chat["id"], customer)
		event.entry = active_entry.name
		return result

	# 2. PDF Purchase Order upload
	if pdf_payload:
		result, updated_entry = handle_pdf_document(
			entry, event, pdf_payload["bytes"], pdf_payload["file_url"], customer
		)
		event.entry = updated_entry.name
		return result

	# 3. Deterministic slash commands & persistent reply keyboard buttons
	cmd = text.strip().split(" ")[0].casefold()
	btn_action = _persistent_button_action(text)

	if cmd in ("/start", "/menu") or btn_action == "home":
		return render_home(entry, sender, customer, edit=False, set_reply_kb=True)

	if cmd == "/help" or btn_action == "help":
		return reply(
			f"<b>{msg.t('help_title', lang)}</b>\n\n{msg.t('help_body', lang)}",
			[kb.nav_row(lang, include_back=False)],
			reply_keyboard=kb.reply_keyboard(lang),
		)

	if btn_action == "cart":
		erp.require_customer(customer)
		entry = _ensure_open_entry(entry, sender, chat["id"], customer)
		event.entry = entry.name
		result = render_cart(entry, customer, edit=False)
		entry.save()
		return result

	if cmd == "/cancel":
		if entry.sales_order:
			return reply(
				"This order request was already created. Use Customer Support to request cancellation.",
				kb.order_ack_kb(entry.sales_order, lang=lang),
			)
		invalidate(entry)
		entry.processing_status = "Cancelled"
		state = state_of(entry)
		state["awaiting_input"] = None
		save_state(entry, state)
		entry.save()
		return reply(msg.t("pending_cancelled", lang), [kb.nav_row(lang, include_back=False)])

	if cmd == "/review":
		erp.require_customer(customer)
		if entry.sales_order:
			return reply(
				f"Your request created <code>{escape(entry.sales_order)}</code>. Browse or search to start a new order.",
				kb.order_ack_kb(entry.sales_order, lang=lang),
			)
		result = review(entry, edit=False)
		entry.save()
		return result

	if text.strip().casefold() in ("/confirm", "confirm order", "உறுதி செய்"):
		sent_at = state_of(entry).get("summary_sent_at")
		if not entry.sales_order and (not sent_at or message.get("date", 0) <= sent_at):
			return reply(
				"Please use Confirm Order on the latest delivered summary, or send /confirm after reading it."
			)
		result = confirm(entry, edit=False)
		entry.save()
		return result

	# 4. Context-driven awaiting input (quantity, search, date, address, PO ref, support details)
	state = state_of(entry)
	if state.get("awaiting_input"):
		handled = _handle_awaiting_input(state["awaiting_input"], text, entry, sender, customer, event.name)
		if handled is not None:
			entry.save()
			return handled

	# 5. Natural language AI interpretation
	if entry.processing_status in ("Ordered", "Cancelled"):
		entry = new_entry(sender, chat["id"], customer, preserve_language=lang)
		event.entry = entry.name
		state = state_of(entry)

	context = {
		"language": lang,
		"current_screen": state.get("screen", "home"),
		"selected_category": state.get("selected_category"),
		"selected_product": state.get("selected_product"),
		"options": state.get("options", []),
		"pending_items": [
			{
				"description": r.original_product_description,
				"item_code": r.item_code,
				"quantity": r.quantity,
				"uom": r.uom,
			}
			for r in entry.items
		],
		"delivery_date": str(entry.requested_delivery_date or ""),
	}
	request = ai_order.extract(text, context)
	entry.original_message = text[:6000]
	entry.telegram_update_id = str(event.update_id)
	entry.input_type = "Text"
	entry.extracted_information = request.model_dump_json()

	public = (
		request.intent in ("product_enquiry", "price_enquiry", "stock_enquiry", "greeting", "unknown")
		and request.history == "none"
	)
	if not public:
		erp.require_customer(customer)

	if request.intent == "greeting":
		result = render_home(entry, sender, customer, edit=False)
	elif request.clarification:
		result = reply(
			escape(request.clarification),
			[kb.nav_row(lang, include_back=True)],
		)
	elif request.intent in ("product_enquiry", "price_enquiry", "stock_enquiry") and request.history == "none":
		line = request.items[0] if request.items else None
		options = state_of(entry).get("options", [])
		if line and line.option and line.option <= len(options):
			matches = [options[line.option - 1]]
		else:
			query_str = request.query or (line.description if line else "")
			matches, exact = erp.search_catalog(
				query=query_str,
				min_price=request.min_price,
				max_price=request.max_price,
				customer=customer,
				limit=30,
			)
			if not matches:
				result = reply(
					msg.t("no_products", lang),
					[[kb.btn(msg.t("btn_browse", lang), "menu:browse", "primary"), kb.btn(msg.t("btn_search", lang), "menu:search")], kb.nav_row(lang)],
				)
				entry.save()
				return result
		result = describe_options(
			entry,
			matches,
			customer,
			max_price=request.max_price,
			min_price=request.min_price,
			quantity=line.quantity if line and line.quantity else 1,
			uom=line.uom if line else None,
		)
	elif request.intent == "order_status":
		if request.reference:
			result = render_order_tracking(entry, customer, request.reference, edit=False)
		else:
			result = render_orders_list(entry, customer, edit=False)
	elif request.intent == "invoice_enquiry":
		if request.reference:
			result = render_invoice_detail(entry, customer, request.reference, edit=False)
		else:
			result = render_invoices_list(entry, customer, edit=False)
	elif request.intent == "outstanding_enquiry":
		result = render_outstanding(entry, customer, edit=False)
	elif request.intent == "support_request" or (request.intent == "cancel_order" and request.reference):
		issue_id = erp.support_record(
			customer,
			request.support_category or ("Cancellation Request" if request.intent == "cancel_order" else "Other Enquiry"),
			request.instructions or request.query or text,
			request.reference,
			event.name,
		)
		result = reply(
			msg.t("support_created", lang, issue=escape(issue_id)),
			[kb.nav_row(lang, include_back=False)],
		)
	elif request.intent == "cancel_order":
		invalidate(entry)
		entry.processing_status = "Cancelled"
		result = reply(msg.t("pending_cancelled", lang), [kb.nav_row(lang, include_back=False)])
	elif request.intent == "confirm_order":
		# An LLM classification can NEVER create a transaction.
		result = reply(
			"Please press the <b>Confirm Order</b> button on your latest summary to place your order.",
			[[kb.btn(msg.t("btn_view_cart", lang), "menu:cart", "primary")], kb.nav_row(lang)],
		)
	elif request.history != "none":
		previous = erp.history(customer, request.query if request.history == "product" else "")
		if not previous:
			result = reply(
				"No matching submitted purchase history was found.",
				[[kb.btn(msg.t("btn_orders", lang), "menu:orders", "primary")], kb.nav_row(lang)],
			)
		elif request.history == "product":
			result = describe_options(entry, previous, customer)
		else:
			invalidate(entry)
			entry.set("items", [])
			for row in previous:
				entry.append(
					"items",
					{**row, "original_product_description": row["item_name"], "matching_status": "Matched"},
				)
			if request.delivery_date:
				entry.requested_delivery_date = str(request.delivery_date)
			result = review(entry, edit=False) if entry.requested_delivery_date else render_cart(entry, customer, edit=False, notice="Items from your previous order have been added to your cart.")
	elif request.intent in ("create_order", "modify_order") or request.review:
		erp.require_customer(customer)
		invalidate(entry)
		state = state_of(entry)
		if request.delivery_date:
			if request.delivery_date < getdate(today()):
				return reply(msg.t("past_date", lang), [kb.nav_row(lang)])
			entry.requested_delivery_date = str(request.delivery_date)
		if request.po_reference is not None:
			entry.customer_po_reference = request.po_reference
		if request.po_date:
			if request.po_date > getdate(today()):
				return reply("The PO date is in the future. Please correct it.", [kb.nav_row(lang)])
			state["po_date"] = str(request.po_date)
		if request.instructions is not None:
			checkout = state.get("checkout") or {}
			checkout["instructions"] = request.instructions
			state["checkout"] = checkout
		save_state(entry, state)
		err = apply_items(entry, request)
		if err is not None:
			result = err
		elif request.review or entry.requested_delivery_date:
			result = review(entry, edit=False)
		else:
			result = render_cart(entry, customer, edit=False, notice="Your cart has been updated.")
	else:
		result = reply(
			msg.t("help_body", lang),
			kb.main_menu(customer, cart_count=len(entry.items), lang=lang),
		)

	entry.save()
	return result

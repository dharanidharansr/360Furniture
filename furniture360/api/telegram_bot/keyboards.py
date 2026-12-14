"""Reusable, mobile-friendly Telegram Inline & Reply Keyboards for Furniture360."""

import hashlib

from furniture360.api.telegram_bot.messages import LANGUAGE_NAMES, money, qty_str, t

SUPPORT_CATEGORIES = (
	"Product Enquiry",
	"Delivery Enquiry",
	"Damaged Product",
	"Cancellation Request",
	"Billing Enquiry",
	"Other Enquiry",
)

PRICE_RANGES = (
	("Under ₹5,000", None, 5000),
	("₹5,000 – ₹15,000", 5000, 15000),
	("₹15,000 – ₹35,000", 15000, 35000),
	("Above ₹35,000", 35000, None),
)


def short_id(value, length=10):
	return hashlib.sha1(str(value).encode("utf-8")).hexdigest()[:length]


def btn(text, callback_data, style=None):
	if len(callback_data.encode("utf-8")) > 64:
		raise ValueError(f"Callback data exceeds 64 bytes: {callback_data}")
	payload = {"text": str(text), "callback_data": callback_data}
	if style in ("primary", "success", "danger"):
		payload["style"] = style
	return payload


def reply_keyboard(lang="en"):
	return {
		"keyboard": [
			[
				{"text": t("btn_main_menu", lang)},
				{"text": t("btn_cart", lang)},
				{"text": t("btn_help", lang)},
			]
		],
		"resize_keyboard": True,
		"is_persistent": True,
	}


def nav_row(lang="en", include_back=True, include_refresh=False):
	row = []
	if include_back:
		row.append(btn(t("btn_back", lang), "nav:back"))
	if include_refresh:
		row.append(btn(t("btn_refresh", lang), "nav:refresh"))
	row.append(btn(t("btn_main_menu", lang), "nav:home"))
	return row


def cancel_home_kb(lang="en"):
	return [[btn(t("btn_cancel", lang), "nav:cancel", "danger"), btn(t("btn_main_menu", lang), "nav:home")]]


def main_menu(customer, cart_count=0, lang="en"):
	if not customer:
		return [
			[btn(t("btn_browse", lang), "menu:browse", "primary"), btn(t("btn_search", lang), "menu:search", "primary")],
			[btn(t("btn_account", lang), "menu:account"), btn(t("btn_settings", lang), "menu:settings")],
		]
	cart_label = f"{t('btn_cart', lang)} ({cart_count})" if cart_count else t("btn_cart", lang)
	return [
		[btn(t("btn_browse", lang), "menu:browse", "primary"), btn(t("btn_search", lang), "menu:search", "primary")],
		[btn(t("btn_place_order", lang), "menu:order"), btn(cart_label, "menu:cart")],
		[btn(t("btn_orders", lang), "menu:orders"), btn(t("btn_track", lang), "menu:track")],
		[btn(t("btn_invoices", lang), "menu:invoices"), btn(t("btn_outstanding", lang), "menu:balance")],
		[btn(t("btn_upload_po", lang), "menu:po"), btn(t("btn_support", lang), "menu:support")],
		[btn(t("btn_account", lang), "menu:account"), btn(t("btn_settings", lang), "menu:settings")],
	]


def categories_kb(categories, lang="en"):
	rows = []
	row = []
	for cat in categories:
		label = f"{cat['name'][:24]} ({cat['count']})"
		row.append(btn(label, f"cat:{short_id(cat['name'], 8)}:1", "primary"))
		if len(row) == 2:
			rows.append(row)
			row = []
	if row:
		rows.append(row)
	rows.append([btn(t("btn_search", lang), "menu:search"), btn(t("btn_filters", lang), "flt:open")])
	rows.append(nav_row(lang, include_back=True, include_refresh=True))
	return rows


def product_list_kb(page_data, prefix="catpg", category_hash=None, lang="en", is_search=False):
	rows = []
	for item in page_data["items"]:
		code = item.get("item_code") or item.get("name")
		name = str(item.get("item_name") or code)[:26]
		price = f" · {money(item['rate'], item.get('currency', 'INR'))}" if item.get("price_available") else ""
		label = f"{name}{price}"[:48]
		rows.append([btn(label, _product_cb(code), "primary")])

	page = page_data["page"]
	total_pages = page_data["total_pages"]
	if total_pages > 1:
		pag = []
		if page > 1:
			cb = f"spage:{page - 1}" if is_search else f"cat:{category_hash}:{page - 1}"
			pag.append(btn(t("btn_prev", lang), cb))
		pag.append(btn(f"{page}/{total_pages}", "nav:refresh"))
		if page < total_pages:
			cb = f"spage:{page + 1}" if is_search else f"cat:{category_hash}:{page + 1}"
			pag.append(btn(t("btn_next", lang), cb))
		rows.append(pag)

	action_row = [btn(t("btn_filters", lang), "flt:open")]
	if is_search:
		action_row.append(btn(t("btn_new_search", lang), "menu:search"))
	rows.append(action_row)
	rows.append(nav_row(lang, include_back=True, include_refresh=True))
	return rows


def _product_cb(code):
	candidate = f"prd:{code}"
	if len(candidate.encode("utf-8")) <= 64:
		return candidate
	return f"prdh:{short_id(code, 12)}"


def product_detail_kb(detail, customer=None, lang="en"):
	qty = qty_str(detail["quantity"])
	uom = detail["uom"]
	rows = [
		[
			btn("−", "qty:dec"),
			btn(f"{qty} {uom}", "qty:set"),
			btn("+", "qty:inc"),
		]
	]
	if len(detail.get("supported_uoms") or []) > 1:
		rows.append([btn(f"UOM: {uom}", "qty:uom")])

	if customer:
		rows.append(
			[
				btn(t("btn_enter_qty", lang), "qty:set"),
				btn(t("btn_add_cart", lang), "qty:add", "primary"),
			]
		)
		rows.append(
			[
				btn(t("btn_view_cart", lang), "menu:cart"),
				btn(t("btn_continue", lang), "menu:browse"),
			]
		)
	else:
		rows.append([btn(t("btn_continue", lang), "menu:browse", "primary")])
	rows.append(nav_row(lang, include_back=True, include_refresh=True))
	return rows


def filters_kb(filters, wood_types, lang="en"):
	rows = []
	if wood_types:
		w_row = []
		for idx, w in enumerate(wood_types):
			mark = "✓ " if filters.get("wood_type") == w else ""
			w_row.append(btn(f"{mark}{w}", f"flt:wood:{idx}"))
			if len(w_row) == 3:
				rows.append(w_row)
				w_row = []
		if w_row:
			rows.append(w_row)

	p_row = []
	for idx, (label, lo, hi) in enumerate(PRICE_RANGES):
		active = filters.get("min_price") == lo and filters.get("max_price") == hi
		mark = "✓ " if active else ""
		p_row.append(btn(f"{mark}{label}", f"flt:price:{idx}"))
		if len(p_row) == 2:
			rows.append(p_row)
			p_row = []
	if p_row:
		rows.append(p_row)

	stock_mark = "✓ " if filters.get("in_stock") else ""
	asc_mark = "✓ " if filters.get("sort_by") == "price_asc" else ""
	desc_mark = "✓ " if filters.get("sort_by") == "price_desc" else ""
	rows.append([btn(f"{stock_mark}In Stock Only", "flt:stock")])
	rows.append(
		[
			btn(f"{asc_mark}Price: Low to High", "flt:sort:asc"),
			btn(f"{desc_mark}Price: High to Low", "flt:sort:desc"),
		]
	)
	rows.append(
		[
			btn(t("btn_clear_filters", lang), "flt:clear", "danger"),
			btn("Apply Filters", "flt:apply", "primary"),
		]
	)
	rows.append(nav_row(lang, include_back=True))
	return rows


def cart_kb(cart_lines, lang="en"):
	rows = []
	for idx, row in enumerate(cart_lines[:8]):
		code = row["item_code"]
		rows.append(
			[
				btn(f"#{idx + 1} −", f"cart:dec:{idx}"),
				btn(f"Qty ({qty_str(row['quantity'])}) · {code[:10]}", f"cart:qty:{idx}"),
				btn(f"#{idx + 1} +", f"cart:inc:{idx}"),
				btn("✕", f"cart:rm:{idx}", "danger"),
			]
		)
	if cart_lines:
		rows.append([btn(t("btn_checkout", lang), "cart:checkout", "primary")])
		rows.append(
			[
				btn(t("btn_continue", lang), "menu:browse"),
				btn(t("btn_clear_cart", lang), "cart:clr", "danger"),
			]
		)
	else:
		rows.append(
			[
				btn(t("btn_browse", lang), "menu:browse", "primary"),
				btn(t("btn_search", lang), "menu:search"),
			]
		)
	rows.append(nav_row(lang, include_back=True, include_refresh=True))
	return rows


def clear_cart_confirm_kb(lang="en"):
	return [
		[
			btn(t("btn_confirm_clear", lang), "cart:clr_yes", "danger"),
			btn(t("btn_keep_cart", lang), "menu:cart", "primary"),
		],
		[btn(t("btn_main_menu", lang), "nav:home")],
	]


def checkout_address_kb(addresses, lang="en"):
	rows = []
	for idx, addr in enumerate(addresses[:8]):
		label = f"{addr.get('address_title') or addr['name']} ({addr.get('city') or ''})"[:42]
		rows.append([btn(label, f"chk:addr:{short_id(addr['name'], 8)}", "primary")])
	rows.append([btn(t("btn_new_address", lang), "chk:addr_new")])
	rows.append(nav_row(lang, include_back=True))
	return rows


def checkout_date_kb(date_choices, prefix="chk:date:", lang="en"):
	rows = []
	row = []
	for iso_date, label in date_choices:
		row.append(btn(label, f"{prefix}{iso_date.replace('-', '')}", "primary"))
		if len(row) == 2:
			rows.append(row)
			row = []
	if row:
		rows.append(row)
	custom_cb = "pdf:date_custom" if prefix == "pdf:date:" else "chk:date_custom"
	rows.append([btn(t("btn_custom_date", lang), custom_cb)])
	rows.append(nav_row(lang, include_back=True))
	return rows


def checkout_options_kb(lang="en"):
	return [
		[btn(t("btn_review_order", lang), "chk:review", "primary")],
		[
			btn(t("btn_add_po_ref", lang), "chk:po"),
			btn(t("btn_add_instr", lang), "chk:instr"),
		],
		nav_row(lang, include_back=True),
	]


def order_summary_kb(entry_name, token, lang="en"):
	full_token = f"{entry_name}:{token}"
	return [
		[btn(t("btn_confirm_order", lang), f"confirm:{full_token}", "success")],
		[
			btn(t("btn_modify_order", lang), f"modify:{full_token}"),
			btn(t("btn_cancel_order", lang), f"cancel:{full_token}", "danger"),
		],
		[btn(t("btn_back_cart", lang), "menu:cart")],
	]


def order_ack_kb(order_name, lang="en"):
	cb_view = _doc_cb("orders:view:", order_name)
	cb_track = _doc_cb("orders:track:", order_name)
	return [
		[btn(t("btn_view_order", lang), cb_view, "primary"), btn(t("btn_track_order", lang), cb_track, "primary")],
		[btn(t("btn_continue", lang), "menu:browse"), btn(t("btn_main_menu", lang), "nav:home")],
	]


def _doc_cb(prefix, name):
	full = prefix + str(name)
	if len(full.encode("utf-8")) <= 64:
		return full
	return f"{prefix}h:{short_id(name, 12)}"


def orders_list_kb(data, status_filter="all", lang="en"):
	filter_defs = [
		("All", "all"),
		("Awaiting", "awaiting_approval"),
		("Confirmed", "confirmed"),
		("Pending", "pending_delivery"),
		("Completed", "completed"),
		("Cancelled", "cancelled"),
	]
	rows = []
	f_row = []
	for label, key in filter_defs:
		mark = "✓ " if status_filter == key else ""
		f_row.append(btn(f"{mark}{label}", f"orders:flt:{key}"))
		if len(f_row) == 3:
			rows.append(f_row)
			f_row = []
	if f_row:
		rows.append(f_row)

	for row in data["orders"]:
		label = f"{row.name} · {money(row['display_total'], row.currency)}"[:48]
		rows.append([btn(label, _doc_cb("orders:view:", row.name), "primary")])

	if data["total_pages"] > 1:
		pag = []
		if data["page"] > 1:
			pag.append(btn(t("btn_prev", lang), f"orders:pg:{data['page'] - 1}"))
		pag.append(btn(f"{data['page']}/{data['total_pages']}", "nav:refresh"))
		if data["page"] < data["total_pages"]:
			pag.append(btn(t("btn_next", lang), f"orders:pg:{data['page'] + 1}"))
		rows.append(pag)

	rows.append(nav_row(lang, include_back=True, include_refresh=True))
	return rows


def order_detail_kb(detail, lang="en"):
	name = detail["name"]
	rows = [
		[
			btn(t("btn_view_items", lang), _doc_cb("orders:items:", name)),
			btn(t("btn_track_delivery", lang), _doc_cb("orders:track:", name), "primary"),
		],
		[btn(t("btn_repeat_order", lang), _doc_cb("orders:repeat:", name), "primary")],
	]
	if detail["docstatus"] != 2:
		rows.append([btn(t("btn_req_cancel", lang), _doc_cb("orders:cancel_req:", name), "danger")])
	rows.append(nav_row(lang, include_back=True, include_refresh=True))
	return rows


def order_tracking_kb(order_name, lang="en"):
	return [
		[
			btn(t("btn_view_order", lang), _doc_cb("orders:view:", order_name)),
			btn(t("btn_refresh", lang), _doc_cb("orders:track:", order_name)),
		],
		[btn(t("btn_support", lang), "menu:support"), btn(t("btn_main_menu", lang), "nav:home")],
	]


def invoices_list_kb(data, lang="en"):
	rows = []
	for inv in data["invoices"]:
		label = f"{inv.name} · {money(inv['display_total'], inv.currency)}"[:48]
		rows.append([btn(label, _doc_cb("inv:view:", inv.name), "primary")])
	if data["total_pages"] > 1:
		pag = []
		if data["page"] > 1:
			pag.append(btn(t("btn_prev", lang), f"inv:pg:{data['page'] - 1}"))
		pag.append(btn(f"{data['page']}/{data['total_pages']}", "nav:refresh"))
		if data["page"] < data["total_pages"]:
			pag.append(btn(t("btn_next", lang), f"inv:pg:{data['page'] + 1}"))
		rows.append(pag)
	rows.append([btn(t("btn_view_outstanding", lang), "menu:balance")])
	rows.append(nav_row(lang, include_back=True, include_refresh=True))
	return rows


def invoice_detail_kb(inv_name, lang="en"):
	return [
		[btn(t("btn_download_pdf", lang), _doc_cb("inv:pdf:", inv_name), "primary")],
		[btn(t("btn_view_outstanding", lang), "menu:balance")],
		nav_row(lang, include_back=True, include_refresh=True),
	]


def outstanding_kb(unpaid_invoices, lang="en"):
	rows = []
	for inv in unpaid_invoices[:6]:
		rows.append(
			[
				btn(
					f"{inv.name} ({money(inv.outstanding_amount, inv.currency)})"[:44],
					_doc_cb("inv:view:", inv.name),
					"primary",
				)
			]
		)
	rows.append([btn(t("btn_invoices", lang), "menu:invoices")])
	rows.append(nav_row(lang, include_back=True, include_refresh=True))
	return rows


def pdf_review_kb(entry_items, lang="en"):
	rows = []
	for idx, row in enumerate(entry_items):
		if row.matching_status != "Matched" or not row.item_code:
			rows.append([btn(f"Select Product (#{idx + 1})", f"pdf:match:{idx}", "primary")])
	if entry_items:
		rows.append(
			[
				btn("Change Quantity", "pdf:qty_menu"),
				btn("Remove Item", "pdf:rm_menu", "danger"),
			]
		)
	rows.append([btn(t("btn_mod_date", lang), "pdf:date")])
	rows.append(
		[
			btn(t("btn_add_to_cart_po", lang), "pdf:add_cart", "primary"),
			btn(t("btn_review_order", lang), "pdf:review", "success"),
		]
	)
	rows.append([btn(t("btn_cancel", lang), "pdf:cancel", "danger"), btn(t("btn_main_menu", lang), "nav:home")])
	return rows


def pdf_item_picker_kb(entry_items, mode="qty", lang="en"):
	rows = []
	prefix = "pdf:qty:" if mode == "qty" else "pdf:rm:"
	style = None if mode == "qty" else "danger"
	for idx, row in enumerate(entry_items[:12]):
		label = f"#{idx + 1} {(row.item_name or row.original_product_description or 'Item')[:32]}"
		rows.append([btn(label, f"{prefix}{idx}", style)])
	rows.append([btn(t("btn_back", lang), "pdf:back")])
	return rows


def pdf_match_options_kb(matches, lang="en"):
	rows = []
	for item in matches[:8]:
		code = item.get("item_code") or item.get("name")
		label = f"{item.get('item_name') or code} [{code}]"[:46]
		cb = f"pdf:pick:{code}" if len(f"pdf:pick:{code}".encode()) <= 64 else f"pdf:pickh:{short_id(code, 10)}"
		rows.append([btn(label, cb, "primary")])
	rows.append([btn(t("btn_back", lang), "pdf:back")])
	return rows


def support_menu_kb(lang="en"):
	rows = []
	row = []
	for idx, cat in enumerate(SUPPORT_CATEGORIES):
		row.append(btn(cat, f"sup:cat:{idx}", "primary"))
		if len(row) == 2:
			rows.append(row)
			row = []
	if row:
		rows.append(row)
	rows.append(nav_row(lang, include_back=True))
	return rows


def support_ref_kb(refs, lang="en"):
	rows = [[btn(ref, _doc_cb("sup:ref:", ref), "primary")] for ref in refs[:6]]
	rows.append([btn(t("btn_skip", lang), "sup:skip")])
	rows.append(nav_row(lang, include_back=True))
	return rows


def account_kb(lang="en"):
	return [
		[btn(t("btn_settings", lang), "menu:settings", "primary"), btn(t("btn_orders", lang), "menu:orders")],
		nav_row(lang, include_back=True, include_refresh=True),
	]


def settings_kb(current_lang="en"):
	rows = []
	for code, label in LANGUAGE_NAMES.items():
		mark = "✓ " if current_lang == code else ""
		rows.append([btn(f"{mark}{label}", f"lang:{code}", "primary" if current_lang == code else None)])
	rows.append(nav_row(current_lang, include_back=True))
	return rows


def place_order_kb(lang="en"):
	return [
		[btn(t("btn_browse", lang), "menu:browse", "primary"), btn(t("btn_search", lang), "menu:search", "primary")],
		[btn(t("btn_upload_po", lang), "menu:po"), btn(t("btn_cart", lang), "menu:cart")],
		nav_row(lang, include_back=True),
	]

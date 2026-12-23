"""Fixed ERP operations. Only explicitly selected customer-safe fields leave here."""

import hashlib
import html
import json
import re

import frappe
from frappe.utils import flt, getdate, strip_html, today

from furniture360.api.commerce_config import company, required

SEARCH_STOPWORDS = {
	"a",
	"an",
	"and",
	"any",
	"below",
	"under",
	"above",
	"over",
	"for",
	"from",
	"in",
	"of",
	"on",
	"or",
	"the",
	"to",
	"with",
	"show",
	"me",
	"find",
	"get",
	"need",
	"want",
	"looking",
	"please",
	"wood",
	"wooden",
	"solid",
	"furniture",
	"small",
	"large",
	"size",
	"price",
	"rs",
	"inr",
}

KNOWN_WOOD_SPECIES = (
	"Teak",
	"Rosewood",
	"Sheesham",
	"Mango Wood",
	"Rubberwood",
	"Acacia",
	"Oak",
	"Walnut",
	"Pine",
	"Mahogany",
	"Sal",
)


def verified_customer(sender):
	name = frappe.db.get_value("Customer", {"custom_telegram_user_id": str(sender), "disabled": 0}, "name")
	if name:
		frappe.get_doc("Customer", name).check_permission("read")
	return name


def require_customer(customer):
	if not customer:
		frappe.throw("Please ask Furniture360 staff to verify and link your Telegram ID first.")
	doc = frappe.get_doc("Customer", customer)
	doc.check_permission("read")
	if doc.disabled:
		frappe.throw("This customer account is disabled.")
	return doc


def owned(doctype, name, customer, submitted=False):
	require_customer(customer)
	# Check ownership before loading a private document or invoking print code.
	filters = {"name": name, "customer": customer, "company": company()}
	if submitted:
		filters["docstatus"] = 1
	if not frappe.db.exists(doctype, filters):
		frappe.throw("No accessible record was found.", frappe.PermissionError)
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")
	return doc


def price_list(customer=None):
	from erpnext.accounts.party import get_default_price_list

	name = get_default_price_list(require_customer(customer)) if customer else None
	name = name or required("public_price_list")
	doc = frappe.get_doc("Price List", name)
	doc.check_permission("read")
	if not doc.enabled or not doc.selling:
		frappe.throw("Selling price list is unavailable. Please contact sales.")
	return doc


def item(code):
	doc = frappe.get_doc("Item", code)
	doc.check_permission("read")
	if (
		doc.disabled
		or not doc.is_sales_item
		or doc.has_variants
		or (doc.end_of_life and getdate(doc.end_of_life) < getdate(today()))
	):
		frappe.throw("This product is not currently available for sale.")
	return doc


def _saleable_items(item_group=None, published_only=False):
	filters = {"disabled": 0, "is_sales_item": 1, "has_variants": 0}
	if item_group:
		filters["item_group"] = item_group
	if published_only and frappe.get_meta("Item").has_field("custom_website_published"):
		filters["custom_website_published"] = 1
	fields = ["name", "item_name", "description", "item_group", "stock_uom", "end_of_life", "image"]
	meta = frappe.get_meta("Item")
	for extra in ("custom_website_published", "custom_website_featured", "custom_public_description"):
		if meta.has_field(extra):
			fields.append(extra)
	rows = frappe.get_list(
		"Item",
		filters=filters,
		fields=fields,
		order_by="item_name asc",
		limit_page_length=5000,
	)
	current_date = getdate(today())
	return [r for r in rows if not r.end_of_life or getdate(r.end_of_life) >= current_date]


def _item_attributes(item_codes):
	attributes = {}
	if not item_codes:
		return attributes
	for row in frappe.get_all(
		"Item Variant Attribute",
		filters={"parent": ["in", item_codes]},
		fields=["parent", "attribute", "attribute_value"],
		limit_page_length=20000,
	):
		attributes.setdefault(row.parent, []).extend([row.attribute, row.attribute_value])
	return attributes


def categories(published_only=False):
	"""Return non-empty Item Groups containing at least one saleable leaf item."""
	allowed_groups = set(
		frappe.get_list("Item Group", filters={"is_group": 0}, pluck="name", limit_page_length=500)
	)
	counts = {}
	for row in _saleable_items(published_only=published_only):
		if row.item_group and (not allowed_groups or row.item_group in allowed_groups):
			counts[row.item_group] = counts.get(row.item_group, 0) + 1
	return [{"name": name, "count": counts[name]} for name in sorted(counts)]


def available_wood_types(published_only=False):
	"""Derive wood types dynamically from real Item Master names, descriptions, and attributes."""
	rows = _saleable_items(published_only=published_only)
	attributes = _item_attributes([r.name for r in rows])
	found = set()
	for row in rows:
		text = f"{row.item_name or ''} {strip_html(row.description or '')} {' '.join(attributes.get(row.name, []))}".casefold()
		for species in KNOWN_WOOD_SPECIES:
			if re.search(rf"\b{re.escape(species.casefold())}\b", text):
				found.add(species)
	return [s for s in KNOWN_WOOD_SPECIES if s in found]


def product_search_words(value):
	"""Match complete catalogue words, including common furniture plurals."""
	plurals = {
		"tables": "table",
		"chairs": "chair",
		"beds": "bed",
		"cots": "cot",
		"sofas": "sofa",
		"wardrobes": "wardrobe",
		"cabinets": "cabinet",
		"bookshelves": "bookshelf",
		"bookcases": "bookcase",
		"shelves": "shelf",
		"desks": "desk",
		"benches": "bench",
		"stools": "stool",
		"units": "unit",
		"couches": "couch",
		"recliners": "recliner",
	}
	plain_text = html.unescape(re.sub(r"<[^>]*>", " ", value or ""))
	return {plurals.get(word, word) for word in re.findall(r"\w+", plain_text.casefold())}


def _safe_quote(code, customer=None, quantity=1, uom=None):
	try:
		return quote(code, customer, quantity, uom)
	except frappe.ValidationError:
		return None


def _matches_filters(row, attributes, wood_type=None):
	if wood_type:
		haystack = (
			f"{row.item_name or ''} {strip_html(row.description or '')} {' '.join(attributes.get(row.name, []))}"
		).casefold()
		if not re.search(rf"\b{re.escape(wood_type.casefold())}\b", haystack):
			return False
	return True


def _allowed_warehouses():
	warehouses = required("warehouses")
	if isinstance(warehouses, str):
		warehouses = json.loads(warehouses)
	return frappe.get_list(
		"Warehouse",
		filters={"name": ["in", warehouses], "company": company(), "disabled": 0, "is_group": 0},
		pluck="name",
	)


def _stock_map_for_codes(codes, item_stock_flags=None):
	clean_codes = [c for c in codes if c]
	if not clean_codes:
		return {}
	allowed = _allowed_warehouses()
	if not allowed:
		return {}
	bins = frappe.get_list(
		"Bin",
		filters={"item_code": ["in", clean_codes], "warehouse": ["in", allowed]},
		fields=[
			"item_code",
			"actual_qty",
			"reserved_qty",
			"reserved_stock",
			"reserved_qty_for_production",
			"reserved_qty_for_sub_contract",
			"reserved_qty_for_production_plan",
		],
		limit_page_length=len(clean_codes) * len(allowed) + 50,
	)
	grouped = {}
	for b in bins:
		free = max(
			0,
			flt(b.actual_qty)
			- sum(
				flt(b.get(k))
				for k in (
					"reserved_qty",
					"reserved_stock",
					"reserved_qty_for_production",
					"reserved_qty_for_sub_contract",
					"reserved_qty_for_production_plan",
				)
			),
		)
		grouped[b.item_code] = grouped.get(b.item_code, 0.0) + free
	return grouped


def _apply_price_stock_sort(rows, customer=None, min_price=None, max_price=None, in_stock_only=False, sort_by=None):
	codes = [row.name if hasattr(row, "name") else row["item_code"] for row in rows]
	stock_map = _stock_map_for_codes(codes)
	enriched = []
	for row in rows:
		code = row.name if hasattr(row, "name") else row["item_code"]
		rate_info = _safe_quote(code, customer, 1, None)
		rate = rate_info["rate"] if rate_info else None
		currency = rate_info["currency"] if rate_info else "INR"
		uom = rate_info["uom"] if rate_info else row.get("stock_uom", "Nos")
		if min_price is not None and (rate is None or rate < flt(min_price)):
			continue
		if max_price is not None and (rate is None or rate > flt(max_price)):
			continue
		available = stock_map.get(code)
		if in_stock_only and (available is None or available <= 0):
			continue
		enriched.append(
			frappe._dict(
				{
					"name": code,
					"item_code": code,
					"item_name": row.item_name,
					"item_group": row.item_group,
					"description": row.description,
					"stock_uom": row.stock_uom,
					"uom": uom,
					"rate": rate,
					"currency": currency,
					"price_available": rate is not None,
					"available_qty": available,
					"availability": (
						"in_stock"
						if available is not None and available > 0
						else ("out_of_stock" if available is not None else "unknown")
					),
					"image": row.get("image")
					if isinstance(row.get("image"), str)
					and row.get("image").startswith(("/files/", "/private/files/"))
					else None,
					"featured": int(row.get("custom_website_featured") or 0),
					"published": int(row.get("custom_website_published") or 0),
					"public_description": strip_html(
						row.get("custom_public_description") or row.get("description") or ""
					).strip(),
				}
			)
		)
	if sort_by == "price_asc":
		enriched.sort(key=lambda r: (r.rate is None, flt(r.rate or 0), r.item_name or ""))
	elif sort_by == "price_desc":
		enriched.sort(key=lambda r: (r.rate is None, -flt(r.rate or 0), r.item_name or ""))
	return enriched


def find_products(
	query="",
	limit=8,
	item_group=None,
	wood_type=None,
	min_price=None,
	max_price=None,
	in_stock_only=False,
	sort_by=None,
	customer=None,
):
	"""Search saleable products by text/code plus optional ERPNext-backed filters."""
	rows, _ = search_catalog(
		query=query,
		item_group=item_group,
		wood_type=wood_type,
		min_price=min_price,
		max_price=max_price,
		in_stock_only=in_stock_only,
		sort_by=sort_by,
		customer=customer,
		limit=limit,
	)
	return rows


def search_catalog(
	query="",
	item_group=None,
	wood_type=None,
	min_price=None,
	max_price=None,
	in_stock_only=False,
	sort_by=None,
	customer=None,
	limit=60,
	published_only=False,
	featured_only=False,
):
	"""Return (matching_items, exact_match) with optional relevance alternatives when exact match is empty."""
	candidates = _saleable_items(item_group=item_group, published_only=published_only)
	if featured_only:
		candidates = [r for r in candidates if int(r.get("custom_website_featured") or 0) == 1]
	attributes = _item_attributes([r.name for r in candidates])
	clean_query = (query or "").strip()
	if clean_query:
		for row in candidates:
			if row.name.casefold() == clean_query.casefold():
				if _matches_filters(row, attributes, wood_type):
					enriched = _apply_price_stock_sort(
						[row], customer, min_price, max_price, in_stock_only, sort_by
					)
					if enriched:
						return enriched[:limit], True
				return [], True

	terms = product_search_words(clean_query)
	product_types = terms & {
		"table",
		"chair",
		"bed",
		"cot",
		"sofa",
		"wardrobe",
		"cabinet",
		"bookshelf",
		"bookcase",
		"desk",
		"bench",
		"stool",
		"sideboard",
	}

	def _match(term_set, enforce_type=True):
		matched = []
		for row in candidates:
			if not _matches_filters(row, attributes, wood_type):
				continue
			haystack = (
				f"{row.name} {row.item_name} {row.description or ''} {row.item_group or ''} "
				+ " ".join(attributes.get(row.name, []))
			)
			identity_words = product_search_words(f"{row.item_name} {row.item_group}")
			if enforce_type and product_types and not product_types.issubset(identity_words):
				continue
			if not term_set or term_set.issubset(product_search_words(haystack)):
				matched.append(row)
		return matched

	exact = True
	matched_rows = _match(terms, enforce_type=True) if terms else [
		r for r in candidates if _matches_filters(r, attributes, wood_type)
	]

	if not matched_rows and terms:
		meaningful = terms - SEARCH_STOPWORDS
		if meaningful:
			matched_rows = _match(meaningful, enforce_type=bool(product_types & meaningful))

	needs_enrichment = any(v is not None for v in (min_price, max_price, sort_by)) or bool(in_stock_only)
	if matched_rows:
		if needs_enrichment:
			enriched = _apply_price_stock_sort(
				matched_rows, customer, min_price, max_price, in_stock_only, sort_by
			)
			if enriched:
				return enriched[:limit], exact
		else:
			return matched_rows[:limit], exact

	# Fallback alternatives without inventing products: score by overlapping meaningful terms.
	meaningful = (terms - SEARCH_STOPWORDS) if terms else set()
	if meaningful:
		scored = []
		for row in candidates:
			if not _matches_filters(row, attributes, wood_type):
				continue
			hay_words = product_search_words(
				f"{row.item_name} {row.item_group} {row.description or ''} {' '.join(attributes.get(row.name, []))}"
			)
			overlap = len(meaningful & hay_words)
			if product_types and product_types & product_search_words(f"{row.item_name} {row.item_group}"):
				overlap += 2
			if overlap > 0:
				scored.append((overlap, row))
		scored.sort(key=lambda pair: (-pair[0], pair[1].item_name or ""))
		if scored:
			alt_rows = [r for _, r in scored]
			if needs_enrichment:
				alt_rows = _apply_price_stock_sort(
					alt_rows, customer, min_price, max_price, in_stock_only, sort_by
				)
			if alt_rows:
				return alt_rows[:limit], False

	return [], True


def category_products(
	item_group=None,
	wood_type=None,
	min_price=None,
	max_price=None,
	in_stock_only=False,
	sort_by=None,
	customer=None,
	page=1,
	page_size=5,
	published_only=False,
	featured_only=False,
):
	"""Return paginated, enriched products for a category and active filters."""
	rows, _ = search_catalog(
		query="",
		item_group=item_group,
		wood_type=wood_type,
		min_price=min_price,
		max_price=max_price,
		in_stock_only=in_stock_only,
		sort_by=sort_by,
		customer=customer,
		limit=5000,
		published_only=published_only,
		featured_only=featured_only,
	)
	needs_full_eval = any(v is not None for v in (min_price, max_price, sort_by)) or bool(in_stock_only)
	if not needs_full_eval:
		total = len(rows)
		total_pages = max(1, (total + page_size - 1) // page_size)
		current_page = min(max(1, int(page or 1)), total_pages)
		start = (current_page - 1) * page_size
		enriched = _apply_price_stock_sort(rows[start : start + page_size], customer)
		return {
			"items": enriched,
			"total": total,
			"page": current_page,
			"total_pages": total_pages,
		}
	enriched = _apply_price_stock_sort(rows, customer, min_price, max_price, in_stock_only, sort_by)
	total = len(enriched)
	total_pages = max(1, (total + page_size - 1) // page_size)
	current_page = min(max(1, int(page or 1)), total_pages)
	start = (current_page - 1) * page_size
	return {
		"items": enriched[start : start + page_size],
		"total": total,
		"page": current_page,
		"total_pages": total_pages,
	}


def catalog_page_from_codes(codes, customer=None, page=1, page_size=5, sort_by=None):
	"""Paginate an existing list of item codes with live pricing and availability."""
	clean_codes = [c for c in codes if c]
	if not clean_codes:
		return {"items": [], "total": 0, "page": 1, "total_pages": 1}
	rows = frappe.get_list(
		"Item",
		filters={"name": ["in", clean_codes], "disabled": 0, "is_sales_item": 1, "has_variants": 0},
		fields=[
			"name",
			"item_name",
			"item_group",
			"description",
			"stock_uom",
			"end_of_life",
			"image",
			"custom_website_published",
			"custom_website_featured",
			"custom_public_description",
		],
		limit_page_length=len(clean_codes),
	)
	current_date = getdate(today())
	by_code = {
		r.name: r
		for r in rows
		if not r.end_of_life or getdate(r.end_of_life) >= current_date
	}
	ordered_rows = [by_code[c] for c in clean_codes if c in by_code]
	enriched = _apply_price_stock_sort(ordered_rows, customer, sort_by=sort_by)
	total = len(enriched)
	total_pages = max(1, (total + page_size - 1) // page_size)
	current_page = min(max(1, int(page or 1)), total_pages)
	start = (current_page - 1) * page_size
	return {
		"items": enriched[start : start + page_size],
		"total": total,
		"page": current_page,
		"total_pages": total_pages,
	}


def stock(code):
	product = item(code)
	if not product.is_stock_item:
		return None
	# Only staff-approved saleable warehouses; exclude transit/damaged stock by configuration.
	warehouses = required("warehouses")
	if isinstance(warehouses, str):
		warehouses = json.loads(warehouses)
	allowed = frappe.get_list(
		"Warehouse",
		filters={"name": ["in", warehouses], "company": company(), "disabled": 0, "is_group": 0},
		pluck="name",
	)
	if not allowed:
		return None
	bins = frappe.get_list(
		"Bin",
		filters={"item_code": code, "warehouse": ["in", allowed]},
		fields=[
			"actual_qty",
			"reserved_qty",
			"reserved_stock",
			"reserved_qty_for_production",
			"reserved_qty_for_sub_contract",
			"reserved_qty_for_production_plan",
		],
		limit_page_length=0,
	)
	if not bins:
		return None
	# SRE and Sales Order reservation can overlap. Subtracting both is deliberately
	# conservative: never promise reserved stock; sales staff can review shortages.
	return sum(
		max(
			0,
			flt(b.actual_qty)
			- sum(
				flt(b.get(k))
				for k in (
					"reserved_qty",
					"reserved_stock",
					"reserved_qty_for_production",
					"reserved_qty_for_sub_contract",
					"reserved_qty_for_production_plan",
				)
			),
		)
		for b in bins
	)


def quote(code, customer=None, quantity=1, uom=None):
	from erpnext.stock.get_item_details import get_item_details, get_price_list_rate

	product = item(code)
	prices = price_list(customer)
	supported = [r.uom for r in product.uoms] or [product.stock_uom]
	if uom and uom not in supported:
		frappe.throw("Please choose a supported UOM for this product.")
	args = frappe._dict(
		doctype="Sales Order",
		company=company(),
		customer=customer,
		item_code=code,
		qty=quantity,
		uom=uom or product.stock_uom,
		selling_price_list=prices.name,
		price_list=prices.name,
		currency=prices.currency,
		price_list_currency=prices.currency,
		transaction_date=today(),
		transaction_type="selling",
	)
	result = get_item_details(args)
	# ERPNext can fall back to another price list. Public users must never see that fallback.
	if not customer:
		public_args = args.copy()
		public_args.update(result)
		public_args.price_list = prices.name
		if not get_price_list_rate(public_args, product).get("price_list_rate"):
			frappe.throw("No authorised public selling price is available.")
	# Apply ERPNext's transaction pricing logic (including percentage/amount rules),
	# rather than treating raw Item Price as the final rate.
	estimate = frappe.new_doc("Sales Order")
	estimate.update(
		{
			"company": company(),
			"customer": customer,
			"transaction_date": today(),
			"delivery_date": today(),
			"selling_price_list": prices.name,
			"currency": prices.currency,
			"order_type": "Sales",
		}
	)
	estimate.append("items", {"item_code": code, "qty": quantity, "uom": args.uom, "delivery_date": today()})
	estimate.set_missing_values()
	estimate.calculate_taxes_and_totals()
	rate = estimate.items[0].rate
	if not rate or rate <= 0:
		frappe.throw("Selling price is unavailable; please contact sales.")
	return {
		"rate": flt(rate),
		"currency": prices.currency,
		"uom": args.uom,
		"conversion_factor": result.get("conversion_factor") or 1,
	}


def product_detail(code, customer=None, quantity=1, uom=None, published_only=False):
	"""Return safe product details, live price calculation, supported UOMs, and availability."""
	product = item(code)
	if published_only and not int(product.get("custom_website_published") or 0):
		frappe.throw("This product is not published for public viewing.", frappe.PermissionError)
	supported_uoms = [r.uom for r in product.uoms] or [product.stock_uom]
	active_uom = uom if uom in supported_uoms else product.stock_uom
	qty = flt(quantity or 1)
	if qty <= 0:
		qty = 1.0
	rate_info = _safe_quote(code, customer, qty, active_uom)
	available = stock(code)
	if available is None:
		availability = "unknown"
	elif available > 0:
		availability = "in_stock"
	else:
		availability = "out_of_stock"
	image = product.image if isinstance(product.image, str) and product.image.startswith(("/files/", "/private/files/")) else None
	public_desc = strip_html(product.get("custom_public_description") or product.description or "").strip()
	return {
		"item_code": product.name,
		"item_name": product.item_name,
		"item_group": product.item_group,
		"description": public_desc,
		"stock_uom": product.stock_uom,
		"supported_uoms": supported_uoms,
		"uom": rate_info["uom"] if rate_info else active_uom,
		"quantity": qty,
		"rate": rate_info["rate"] if rate_info else None,
		"currency": rate_info["currency"] if rate_info else "INR",
		"amount": flt(rate_info["rate"] * qty, 2) if rate_info else None,
		"price_available": rate_info is not None,
		"available_qty": available,
		"availability": availability,
		"image": image,
		"published": int(product.get("custom_website_published") or 0),
		"featured": int(product.get("custom_website_featured") or 0),
	}


def customer_addresses(customer):
	"""Return active ERPNext shipping/billing addresses linked to this customer."""
	require_customer(customer)
	names = frappe.get_all(
		"Dynamic Link",
		filters={"link_doctype": "Customer", "link_name": customer, "parenttype": "Address"},
		pluck="parent",
		limit_page_length=50,
	)
	if not names:
		return []
	rows = frappe.get_list(
		"Address",
		filters={"name": ["in", names], "disabled": 0},
		fields=[
			"name",
			"address_title",
			"address_type",
			"address_line1",
			"address_line2",
			"city",
			"state",
			"pincode",
			"country",
			"phone",
			"is_shipping_address",
			"is_primary_address",
		],
		order_by="is_shipping_address desc, is_primary_address desc, creation asc",
		limit_page_length=20,
	)
	result = []
	for r in rows:
		parts = [
			p
			for p in (
				r.address_line1,
				r.address_line2,
				r.city,
				f"{r.state} - {r.pincode}" if r.state and r.pincode else (r.state or r.pincode),
				r.country,
			)
			if p
		]
		r["display"] = ", ".join(parts)
		result.append(r)
	return result


def verify_customer_address(customer, address_name):
	"""Verify that an Address belongs to the customer and is enabled."""
	require_customer(customer)
	if not address_name:
		return None
	linked = frappe.db.exists(
		"Dynamic Link",
		{"link_doctype": "Customer", "link_name": customer, "parenttype": "Address", "parent": address_name},
	)
	if not linked or not frappe.db.exists("Address", {"name": address_name, "disabled": 0}):
		frappe.throw("Selected delivery address is not available for your account.", frappe.PermissionError)
	return address_name


def customer_profile(customer):
	"""Return safe customer-facing account profile without internal pricing or ledger fields."""
	doc = require_customer(customer)
	phone = doc.mobile_no
	email = doc.email_id
	if not phone or not email:
		contact_names = frappe.get_all(
			"Dynamic Link",
			filters={"link_doctype": "Customer", "link_name": customer, "parenttype": "Contact"},
			pluck="parent",
			limit_page_length=10,
		)
		for cname in contact_names:
			c = frappe.db.get_value("Contact", cname, ["mobile_no", "phone", "email_id"], as_dict=True)
			if c:
				phone = phone or c.mobile_no or c.phone
				email = email or c.email_id
				if phone and email:
					break
	return {
		"name": doc.name,
		"customer_name": doc.customer_name,
		"customer_type": doc.customer_type,
		"customer_group": doc.customer_group,
		"mobile_no": phone,
		"email_id": email,
		"portal_status": doc.get("custom_portal_status") or "Approved",
		"portal_type": doc.get("custom_portal_type") or "",
		"preferred_language": doc.get("custom_preferred_language") or "en",
		"addresses": customer_addresses(customer),
	}


def customer_credit_limit(customer):
	"""Return approved credit limit for company() if configured on the Customer master."""
	doc = require_customer(customer)
	comp = company()
	for row in doc.get("credit_limits") or []:
		if row.company == comp and flt(row.credit_limit) > 0:
			return {"credit_limit": flt(row.credit_limit), "bypass_credit_limit_check": int(row.bypass_credit_limit_check or 0)}
	return None


def payment_history(customer, limit=20):
	"""Return recent submitted Payment Entries for this verified customer."""
	require_customer(customer)
	rows = frappe.get_list(
		"Payment Entry",
		filters={"party_type": "Customer", "party": customer, "company": company(), "docstatus": 1},
		fields=["name", "posting_date", "paid_amount", "paid_from_account_currency", "mode_of_payment", "reference_no"],
		order_by="posting_date desc, creation desc",
		limit_page_length=limit,
	)
	return rows


def preview(entry):
	customer = require_customer(entry.customer)
	if not entry.items or any(not r.item_code or not r.quantity for r in entry.items):
		frappe.throw("Please resolve all products and quantities first.")
	if not entry.requested_delivery_date or getdate(entry.requested_delivery_date) < getdate(today()):
		frappe.throw("Please provide a requested delivery date today or later.")
	prices = price_list(customer.name)
	state = json.loads(entry.conversation_state or "{}")
	checkout = state.get("checkout") or {}
	shipping_address_name = checkout.get("shipping_address_name")
	if shipping_address_name:
		verify_customer_address(customer.name, shipping_address_name)

	doc = frappe.new_doc("Sales Order")
	doc.update(
		{
			"customer": customer.name,
			"company": company(),
			"transaction_date": today(),
			"delivery_date": entry.requested_delivery_date,
			"selling_price_list": prices.name,
			"currency": prices.currency,
			"order_type": "Sales",
			"po_no": entry.customer_po_reference,
		}
	)
	if shipping_address_name:
		doc.shipping_address_name = shipping_address_name
	doc.po_date = state.get("po_date")

	terms_parts = []
	raw_instructions = checkout.get("instructions") or state.get("instructions")
	if raw_instructions:
		terms_parts.append(html.escape(str(raw_instructions)))
	if checkout.get("new_address_text"):
		terms_parts.append("Requested New Delivery Address: " + html.escape(str(checkout["new_address_text"])))
	doc.terms = "\n".join(terms_parts) if terms_parts else ""

	for row in entry.items:
		item(row.item_code)
		quote(row.item_code, customer.name, row.quantity, row.uom)  # fail closed on missing price/UOM
		doc.append(
			"items",
			{
				"item_code": row.item_code,
				"qty": row.quantity,
				"uom": row.uom,
				"delivery_date": entry.requested_delivery_date,
			},
		)
	doc.set_missing_values()
	doc.calculate_taxes_and_totals()
	doc.run_method("validate")
	return doc


def snapshot(doc):
	# Include every customer commitment, tax line, currency, rate and address in confirmation.
	keys = (
		"customer",
		"company",
		"transaction_date",
		"delivery_date",
		"selling_price_list",
		"currency",
		"conversion_rate",
		"po_no",
		"po_date",
		"terms",
		"customer_address",
		"shipping_address_name",
		"address_display",
		"shipping_address",
		"taxes_and_charges",
		"total",
		"net_total",
		"total_taxes_and_charges",
		"grand_total",
		"rounded_total",
		"rounding_adjustment",
		"discount_amount",
		"additional_discount_percentage",
		"payment_terms_template",
	)
	data = {k: doc.get(k) for k in keys}
	data["items"] = [
		{
			k: row.get(k)
			for k in (
				"item_code",
				"item_name",
				"description",
				"qty",
				"uom",
				"conversion_factor",
				"rate",
				"amount",
				"net_rate",
				"net_amount",
				"discount_percentage",
				"delivery_date",
				"item_tax_template",
				"is_free_item",
			)
		}
		for row in doc.items
	]
	for row in data["items"]:
		row["is_free_item"] = int(row["is_free_item"] or 0)
	data["taxes"] = [
		{
			k: row.get(k)
			for k in ("charge_type", "description", "rate", "tax_amount", "included_in_print_rate", "total")
		}
		for row in doc.taxes
	]
	data["stock"] = {r.item_code: stock(r.item_code) for r in doc.items}
	return json.dumps(data, sort_keys=True, default=str, ensure_ascii=False)


def po_key(customer, reference):
	if not reference:
		return None
	normalized = " ".join(reference.casefold().split())
	return hashlib.sha256((company() + "\0" + customer + "\0" + normalized).encode()).hexdigest()


def history(customer, query=""):
	require_customer(customer)
	orders_list = frappe.get_list(
		"Sales Order",
		filters={"customer": customer, "company": company(), "docstatus": 1},
		pluck="name",
		order_by="transaction_date desc, creation desc",
		limit_page_length=20,
	)
	matches = []
	terms = query.casefold().split()
	for name in orders_list:
		order = owned("Sales Order", name, customer, submitted=True)
		if not query:
			if len(order.items) > 20:
				frappe.throw("Please ask sales to repeat orders containing more than 20 lines.")
			return [
				{"item_code": r.item_code, "item_name": r.item_name, "quantity": r.qty, "uom": r.uom}
				for r in order.items
				if not r.is_free_item
			]
		for row in order.items:
			text = f"{row.item_code} {row.item_name} {row.description}".casefold()
			if all(t in text for t in terms) and not any(r["item_code"] == row.item_code for r in matches):
				matches.append(
					{
						"item_code": row.item_code,
						"item_name": row.item_name,
						"quantity": row.qty,
						"uom": row.uom,
					}
				)
	return matches[:20]


def _order_stage(order):
	if order.docstatus == 0:
		return "awaiting_approval"
	if order.docstatus == 2:
		return "cancelled"
	if order.status in ("Closed", "On Hold"):
		return order.status.lower().replace(" ", "_")
	if flt(order.per_delivered) >= 100:
		return "completed"
	if flt(order.per_delivered) > 0:
		return "partially_delivered"
	return "confirmed"


def orders(customer, status_filter="all", page=1, page_size=5):
	"""Return paginated Sales Orders owned by the customer with verified ERPNext status."""
	require_customer(customer)
	filters = {"customer": customer, "company": company()}
	if status_filter == "awaiting_approval":
		filters["docstatus"] = 0
	elif status_filter == "confirmed":
		filters["docstatus"] = 1
		filters["status"] = ["not in", ["Closed", "Cancelled"]]
	elif status_filter == "pending_delivery":
		filters["docstatus"] = 1
		filters["per_delivered"] = ["<", 100]
		filters["status"] = ["not in", ["Closed", "Completed", "Cancelled"]]
	elif status_filter == "completed":
		filters["docstatus"] = 1
		filters["per_delivered"] = [">=", 100]
	elif status_filter == "cancelled":
		filters["docstatus"] = 2

	all_rows = frappe.get_list(
		"Sales Order",
		filters=filters,
		fields=[
			"name",
			"transaction_date",
			"delivery_date",
			"currency",
			"grand_total",
			"rounded_total",
			"docstatus",
			"status",
			"per_delivered",
			"per_billed",
			"po_no",
		],
		order_by="creation desc",
		limit_page_length=200,
	)
	for row in all_rows:
		row["stage"] = _order_stage(row)
		row["display_total"] = flt(row.rounded_total or row.grand_total)
	total = len(all_rows)
	total_pages = max(1, (total + page_size - 1) // page_size)
	current_page = min(max(1, int(page or 1)), total_pages)
	start = (current_page - 1) * page_size
	return {
		"orders": all_rows[start : start + page_size],
		"total": total,
		"page": current_page,
		"total_pages": total_pages,
	}


def order_detail(customer, order_name):
	"""Return verified Sales Order details and line items."""
	doc = owned("Sales Order", order_name, customer)
	return {
		"name": doc.name,
		"transaction_date": doc.transaction_date,
		"delivery_date": doc.delivery_date,
		"currency": doc.currency,
		"net_total": flt(doc.net_total),
		"total_taxes_and_charges": flt(doc.total_taxes_and_charges),
		"discount_amount": flt(doc.discount_amount),
		"grand_total": flt(doc.rounded_total or doc.grand_total),
		"docstatus": doc.docstatus,
		"status": doc.status,
		"stage": _order_stage(doc),
		"per_delivered": flt(doc.per_delivered),
		"per_billed": flt(doc.per_billed),
		"billing_status": doc.billing_status or ("Fully Billed" if flt(doc.per_billed) >= 100 else "Pending Billing"),
		"delivery_status": doc.delivery_status or ("Fully Delivered" if flt(doc.per_delivered) >= 100 else "Pending Delivery"),
		"shipping_address": strip_html(doc.shipping_address or "").strip(),
		"po_no": doc.po_no,
		"items": [
			{
				"item_code": r.item_code,
				"item_name": r.item_name,
				"qty": flt(r.qty),
				"uom": r.uom,
				"rate": flt(r.rate),
				"amount": flt(r.amount),
				"delivered_qty": flt(r.delivered_qty),
				"is_free_item": int(r.is_free_item or 0),
			}
			for r in doc.items
		],
	}


def order_tracking(customer, order_name):
	"""Return only verified ERPNext milestones for a customer's Sales Order."""
	doc = owned("Sales Order", order_name, customer)
	deliveries = frappe.get_all(
		"Delivery Note Item",
		filters={"against_sales_order": doc.name, "docstatus": 1},
		pluck="parent",
		limit_page_length=20,
	)
	delivery_notes = []
	can_read_evidence = frappe.has_permission("Dispatch Evidence", "read")
	for dn_name in sorted(set(deliveries)):
		dn = owned("Delivery Note", dn_name, customer, submitted=True)
		packing_approved = None
		if can_read_evidence and frappe.db.exists("Dispatch Evidence", {"delivery_note": dn.name}):
			packing_approved = bool(
				frappe.db.get_value("Dispatch Evidence", {"delivery_note": dn.name}, "packing_approved")
			)
		delivery_notes.append(
			{
				"name": dn.name,
				"posting_date": dn.posting_date,
				"status": dn.status,
				"packing_approved": packing_approved,
			}
		)

	milestones = [
		{"key": "received", "done": True, "date": doc.transaction_date},
	]
	if doc.docstatus == 2:
		milestones.append({"key": "cancelled", "done": True, "date": None})
	else:
		approved = doc.docstatus == 1
		milestones.append({"key": "approved", "done": approved, "date": None})
		if approved:
			milestones.append(
				{
					"key": "pending_fulfilment",
					"done": flt(doc.per_delivered) < 100 and not delivery_notes,
					"date": doc.delivery_date,
				}
			)
			if flt(doc.per_delivered) > 0 and flt(doc.per_delivered) < 100:
				milestones.append({"key": "partially_delivered", "done": True, "date": None})
			elif flt(doc.per_delivered) >= 100:
				milestones.append({"key": "delivery_notes_completed", "done": True, "date": None})

	return {
		"name": doc.name,
		"stage": _order_stage(doc),
		"delivery_date": doc.delivery_date,
		"per_delivered": flt(doc.per_delivered),
		"milestones": milestones,
		"delivery_notes": delivery_notes,
	}


def repeat_order_items(customer, order_name):
	"""Copy eligible active items from a customer's Sales Order for cart re-entry."""
	doc = owned("Sales Order", order_name, customer)
	eligible = []
	skipped = []
	for row in doc.items:
		if row.is_free_item:
			continue
		try:
			item(row.item_code)
			quote(row.item_code, customer, row.qty, row.uom)
			eligible.append(
				{
					"item_code": row.item_code,
					"item_name": row.item_name,
					"quantity": flt(row.qty),
					"uom": row.uom,
				}
			)
		except frappe.ValidationError, frappe.DoesNotExistError:
			skipped.append(row.item_code)
	return eligible, skipped


def order_status(customer, reference=None):
	require_customer(customer)
	filters = {"customer": customer, "company": company()}
	if reference:
		filters["name"] = owned("Sales Order", reference, customer).name
	order_rows = frappe.get_list(
		"Sales Order",
		filters=filters,
		fields=["name", "docstatus", "per_delivered", "status", "delivery_date"],
		order_by="creation desc",
		limit_page_length=10,
	)
	lines = []
	for order in order_rows:
		status = "Awaiting Review" if order.docstatus == 0 else "Order Confirmed / Pending Delivery"
		if order.docstatus == 2:
			status = "Cancelled"
		elif order.docstatus == 1:
			if order.per_delivered >= 100:
				status = "Delivered"
			elif order.per_delivered > 0:
				status = "Partially Delivered"
			if order.status in ("Closed", "On Hold"):
				status = order.status
		lines.append(f"{order.name}: {status}; requested date {order.delivery_date}")
		deliveries = frappe.get_all(
			"Delivery Note Item",
			filters={"against_sales_order": order.name, "docstatus": 1},
			pluck="parent",
			limit_page_length=20,
		)
		for name in sorted(set(deliveries)):
			delivery = owned("Delivery Note", name, customer, submitted=True)
			lines.append(f"  Delivery Note {delivery.name}, posted {delivery.posting_date}")
	return "\n".join(lines) or "No orders were found for your account."


def invoices(customer, reference=None):
	require_customer(customer)
	filters = {"customer": customer, "company": company(), "docstatus": 1}
	if reference:
		filters["name"] = owned("Sales Invoice", reference, customer, submitted=True).name
	return frappe.get_list(
		"Sales Invoice",
		filters=filters,
		fields=[
			"name",
			"posting_date",
			"due_date",
			"currency",
			"grand_total",
			"rounded_total",
			"outstanding_amount",
			"status",
		],
		order_by="posting_date desc, creation desc",
		limit_page_length=50,
	)


def invoices_page(customer, page=1, page_size=5):
	rows = invoices(customer)
	for r in rows:
		base_total = flt(r.rounded_total or r.grand_total)
		r["display_total"] = base_total
		r["paid_amount"] = max(0.0, flt(base_total - flt(r.outstanding_amount), 2))
	total = len(rows)
	total_pages = max(1, (total + page_size - 1) // page_size)
	current_page = min(max(1, int(page or 1)), total_pages)
	start = (current_page - 1) * page_size
	return {
		"invoices": rows[start : start + page_size],
		"total": total,
		"page": current_page,
		"total_pages": total_pages,
	}


def invoice_detail(customer, name):
	doc = owned("Sales Invoice", name, customer, submitted=True)
	base_total = flt(doc.rounded_total or doc.grand_total)
	outstanding_amt = flt(doc.outstanding_amount)
	return {
		"name": doc.name,
		"posting_date": doc.posting_date,
		"due_date": doc.due_date,
		"currency": doc.currency,
		"grand_total": base_total,
		"outstanding_amount": outstanding_amt,
		"paid_amount": max(0.0, flt(base_total - outstanding_amt, 2)),
		"status": doc.status,
	}


def invoice_pdf(customer, name):
	doc = owned("Sales Invoice", name, customer, submitted=True)
	doc.check_permission("print")
	return frappe.get_print("Sales Invoice", name, print_format="Standard", as_pdf=True)


def outstanding_summary(customer):
	"""Return structured receivable balance and unpaid invoices from ERPNext report."""
	require_customer(customer)
	if not frappe.has_permission("Sales Invoice", "read"):
		frappe.throw("Invoice access is unavailable.", frappe.PermissionError)
	from erpnext.accounts.report.accounts_receivable_summary.accounts_receivable_summary import execute

	_, balances = execute(
		{
			"company": company(),
			"party_type": "Customer",
			"party": [customer],
			"report_date": today(),
			"in_party_currency": 1,
		}
	)
	party_balances = [
		{"currency": r.currency, "outstanding": flt(r.outstanding)}
		for r in balances
		if r.get("party") == customer and r.get("party_type") == "Customer" and flt(r.outstanding) != 0
	]
	rows = frappe.get_list(
		"Sales Invoice",
		filters={"customer": customer, "company": company(), "docstatus": 1, "outstanding_amount": ["!=", 0]},
		fields=["name", "currency", "outstanding_amount", "due_date", "status"],
		order_by="due_date asc",
		limit_page_length=50,
	)
	return {"balances": party_balances, "invoices": rows}


def outstanding(customer):
	summary = outstanding_summary(customer)
	text = [f"Outstanding balance {r['currency']}: {r['outstanding']:,.2f}" for r in summary["balances"]]
	text += [
		f"{r.name}: {r.currency} {r.outstanding_amount:,.2f}; due {r.due_date}" for r in summary["invoices"][:30]
	]
	if len(summary["invoices"]) > 30:
		text.append(
			f"Showing 30 of {len(summary['invoices'])} invoices. Contact accounts for the full statement."
		)
	return "\n".join(text) if text else "There is no outstanding receivable balance on your account."


def support_record(customer, category, details, reference=None, event_name="telegram"):
	"""Verify optional reference ownership and insert a standard ERPNext Issue."""
	require_customer(customer)
	if reference:
		for doctype in ("Sales Order", "Sales Invoice", "Delivery Note"):
			if frappe.db.exists(doctype, {"name": reference, "customer": customer, "company": company()}):
				owned(doctype, reference, customer)
				break
		else:
			frappe.throw("No accessible record was found.", frappe.PermissionError)
	doc = frappe.new_doc("Issue")
	label = category or "Customer Enquiry"
	payload = {
		"subject": f"{label} ({event_name})"[:140],
		"customer": customer,
		"description": html.escape(
			(details or "Customer requests assistance") + ("\nReference: " + reference if reference else "")
		),
	}
	if category and frappe.db.exists("Issue Type", category):
		payload["issue_type"] = category
	doc.update(payload)
	doc.insert()
	return doc.name


def support(customer, request, event_name):
	category = getattr(request, "support_category", None)
	details = request.instructions or request.query or "Customer requests assistance"
	issue_name = support_record(customer, category, details, request.reference, event_name)
	return f"Request {issue_name} registered for staff review. Existing transactions have not been cancelled."

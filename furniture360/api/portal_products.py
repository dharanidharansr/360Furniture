"""Public and authenticated role-priced product catalogue APIs."""

import frappe
from frappe.utils import flt

from furniture360.api import erp_queries as erp
from furniture360.api.portal_auth import require_portal_customer, run_as_commerce


def _clean_product_summary(row):
	return {
		"item_code": row.get("item_code") or row.get("name"),
		"item_name": row.get("item_name"),
		"item_group": row.get("item_group"),
		"description": row.get("public_description") or "",
		"uom": row.get("uom") or row.get("stock_uom") or "Nos",
		"rate": row.get("rate"),
		"currency": row.get("currency") or "INR",
		"price_available": bool(row.get("price_available")),
		"availability": row.get("availability") or "unknown",
		"available_qty": row.get("available_qty"),
		"image": row.get("image"),
		"featured": bool(row.get("featured")),
	}


@frappe.whitelist(allow_guest=True)
def public_catalogue(
	category=None,
	search=None,
	wood_type=None,
	min_price=None,
	max_price=None,
	sort_by=None,
	featured_only=0,
	page=1,
	page_size=12,
):
	"""Public retail catalogue: strictly published items and Standard Retail Selling prices."""
	page = max(1, int(page or 1))
	page_size = min(max(1, int(page_size or 12)), 48)
	min_p = flt(min_price) if min_price not in (None, "") else None
	max_p = flt(max_price) if max_price not in (None, "") else None
	featured = bool(int(featured_only or 0))

	def _query():
		cats = erp.categories(published_only=True)
		woods = erp.available_wood_types(published_only=True)
		if search or featured:
			rows, exact = erp.search_catalog(
				query=search or "",
				item_group=category or None,
				wood_type=wood_type or None,
				min_price=min_p,
				max_price=max_p,
				sort_by=sort_by or None,
				customer=None,
				limit=500,
				published_only=True,
				featured_only=featured,
			)
			enriched = erp._apply_price_stock_sort(
				rows, customer=None, min_price=min_p, max_price=max_p, sort_by=sort_by or None
			)
			total = len(enriched)
			total_pages = max(1, (total + page_size - 1) // page_size)
			cur = min(page, total_pages)
			start = (cur - 1) * page_size
			page_items = enriched[start : start + page_size]
		else:
			exact = True
			res = erp.category_products(
				item_group=category or None,
				wood_type=wood_type or None,
				min_price=min_p,
				max_price=max_p,
				sort_by=sort_by or None,
				customer=None,
				page=page,
				page_size=page_size,
				published_only=True,
			)
			page_items = res["items"]
			total = res["total"]
			cur = res["page"]
			total_pages = res["total_pages"]
		return {
			"items": [_clean_product_summary(r) for r in page_items],
			"total": total,
			"page": cur,
			"total_pages": total_pages,
			"exact_match": exact,
			"categories": cats,
			"wood_types": woods,
		}

	return run_as_commerce(_query)


@frappe.whitelist(allow_guest=True)
def public_product(item_code):
	"""Public product detail with Standard Retail Selling rate and related published items."""

	def _query():
		detail = erp.product_detail(item_code, customer=None, quantity=1, published_only=True)
		rel_res = erp.category_products(
			item_group=detail["item_group"],
			customer=None,
			page=1,
			page_size=5,
			published_only=True,
		)
		related = [
			_clean_product_summary(r)
			for r in rel_res["items"]
			if (r.get("item_code") or r.get("name")) != item_code
		][:4]
		return {"product": detail, "related": related}

	return run_as_commerce(_query)


@frappe.whitelist()
def portal_catalogue(
	category=None,
	search=None,
	wood_type=None,
	min_price=None,
	max_price=None,
	in_stock=0,
	sort_by=None,
	page=1,
	page_size=12,
):
	"""Authenticated customer/dealer catalogue priced using caller's assigned Price List."""
	ctx = require_portal_customer()
	customer = ctx["customer"]
	published_only = ctx["role"] == "customer"
	page = max(1, int(page or 1))
	page_size = min(max(1, int(page_size or 12)), 60)
	min_p = flt(min_price) if min_price not in (None, "") else None
	max_p = flt(max_price) if max_price not in (None, "") else None
	in_stock_only = bool(int(in_stock or 0))

	def _query():
		cats = erp.categories(published_only=published_only)
		woods = erp.available_wood_types(published_only=published_only)
		pl = erp.price_list(customer)
		if search:
			rows, exact = erp.search_catalog(
				query=search,
				item_group=category or None,
				wood_type=wood_type or None,
				min_price=min_p,
				max_price=max_p,
				in_stock_only=in_stock_only,
				sort_by=sort_by or None,
				customer=customer,
				limit=500,
				published_only=published_only,
			)
			enriched = erp._apply_price_stock_sort(
				rows,
				customer=customer,
				min_price=min_p,
				max_price=max_p,
				in_stock_only=in_stock_only,
				sort_by=sort_by or None,
			)
			total = len(enriched)
			total_pages = max(1, (total + page_size - 1) // page_size)
			cur = min(page, total_pages)
			start = (cur - 1) * page_size
			page_items = enriched[start : start + page_size]
		else:
			exact = True
			res = erp.category_products(
				item_group=category or None,
				wood_type=wood_type or None,
				min_price=min_p,
				max_price=max_p,
				in_stock_only=in_stock_only,
				sort_by=sort_by or None,
				customer=customer,
				page=page,
				page_size=page_size,
				published_only=published_only,
			)
			page_items = res["items"]
			total = res["total"]
			cur = res["page"]
			total_pages = res["total_pages"]
		return {
			"items": [_clean_product_summary(r) for r in page_items],
			"total": total,
			"page": cur,
			"total_pages": total_pages,
			"exact_match": exact,
			"categories": cats,
			"wood_types": woods,
			"price_list": pl.name,
			"currency": pl.currency,
		}

	return run_as_commerce(_query)


@frappe.whitelist()
def portal_product(item_code, quantity=1, uom=None):
	ctx = require_portal_customer()
	customer = ctx["customer"]
	published_only = ctx["role"] == "customer"
	qty = max(1.0, min(10000.0, flt(quantity or 1)))

	def _query():
		detail = erp.product_detail(
			item_code, customer=customer, quantity=qty, uom=uom or None, published_only=published_only
		)
		rel_res = erp.category_products(
			item_group=detail["item_group"],
			customer=customer,
			page=1,
			page_size=5,
			published_only=published_only,
		)
		related = [
			_clean_product_summary(r)
			for r in rel_res["items"]
			if (r.get("item_code") or r.get("name")) != item_code
		][:4]
		return {"product": detail, "related": related}

	return run_as_commerce(_query)

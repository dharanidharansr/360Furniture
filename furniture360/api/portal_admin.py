"""Administration portal APIs executing under authenticated employee permissions."""

import json
import os

import frappe
from frappe.utils import add_days, flt, getdate, now_datetime, strip_html, today

from furniture360.api import commerce_config, commerce_setup
from furniture360.api.portal_auth import DEALER_GROUPS, require_portal_admin


def _order_channel(row):
	if row.get("custom_commerce_channel"):
		return row.custom_commerce_channel
	if row.get("custom_commerce_request"):
		return "Telegram"
	return "ERPNext"


@frappe.whitelist()
def admin_dashboard(date_from=None, date_to=None):
	require_portal_admin()
	frappe.has_permission("Sales Order", "read", throw=True)
	comp = commerce_config.company()
	d_from = str(getdate(date_from)) if date_from else str(add_days(today(), -90))
	d_to = str(getdate(date_to)) if date_to else str(today())

	orders = frappe.get_list(
		"Sales Order",
		filters={"company": comp, "transaction_date": ["between", [d_from, d_to]]},
		fields=[
			"name",
			"customer",
			"customer_name",
			"transaction_date",
			"grand_total",
			"rounded_total",
			"docstatus",
			"status",
			"per_delivered",
			"custom_commerce_channel",
			"custom_commerce_request",
		],
		order_by="transaction_date asc",
		limit_page_length=2000,
	)
	sales_value = 0.0
	awaiting_approval = 0
	confirmed = 0
	pending_deliveries = 0
	channel_counts = {"Customer Portal": 0, "Dealer Portal": 0, "Telegram": 0, "ERPNext": 0}
	trend_map = {}

	for o in orders:
		amt = flt(o.rounded_total or o.grand_total)
		ch = _order_channel(o)
		channel_counts[ch] = channel_counts.get(ch, 0) + 1
		if o.docstatus == 0:
			awaiting_approval += 1
		elif o.docstatus == 1:
			confirmed += 1
			sales_value += amt
			if flt(o.per_delivered) < 100 and o.status not in ("Closed", "Completed"):
				pending_deliveries += 1
		if o.docstatus != 2:
			day_key = str(o.transaction_date)
			bucket = trend_map.setdefault(day_key, {"date": day_key, "value": 0.0, "orders": 0})
			bucket["value"] = round(bucket["value"] + amt, 2)
			bucket["orders"] += 1

	ai_orders = (
		frappe.db.count("AI Smart Order Entry", {"sales_order": ["is", "set"]})
		if frappe.has_permission("AI Smart Order Entry", "read")
		else 0
	)
	active_customers = (
		frappe.db.count("Customer", {"disabled": 0, "customer_group": ["not in", list(DEALER_GROUPS)]})
		if frappe.has_permission("Customer", "read")
		else 0
	)
	active_dealers = (
		frappe.db.count("Customer", {"disabled": 0, "customer_group": ["in", list(DEALER_GROUPS)]})
		if frappe.has_permission("Customer", "read")
		else 0
	)
	pending_dealers = (
		frappe.db.count("Portal Registration", {"account_type": "Dealer", "approval_status": "Pending Approval"})
		if frappe.db.exists("DocType", "Portal Registration")
		and frappe.has_permission("Portal Registration", "read")
		else (
			frappe.db.count("Customer", {"custom_portal_status": "Pending Approval"})
			if frappe.has_permission("Customer", "read")
			else 0
		)
	)
	pending_registrations = (
		frappe.db.count("Portal Registration", {"approval_status": "Pending Approval"})
		if frappe.db.exists("DocType", "Portal Registration")
		and frappe.has_permission("Portal Registration", "read")
		else pending_dealers
	)
	outstanding_rows = (
		frappe.get_list(
			"Sales Invoice",
			filters={"company": comp, "docstatus": 1, "outstanding_amount": [">", 0]},
			fields=["outstanding_amount"],
			limit_page_length=2000,
		)
		if frappe.has_permission("Sales Invoice", "read")
		else []
	)
	outstanding_total = sum(flt(r.outstanding_amount) for r in outstanding_rows)
	open_support = (
		frappe.db.count("Issue", {"status": ["in", ["Open", "Replied"]]})
		if frappe.db.exists("DocType", "Issue") and frappe.has_permission("Issue", "read")
		else 0
	)

	return {
		"date_from": d_from,
		"date_to": d_to,
		"metrics": {
			"sales_value": round(sales_value, 2),
			"awaiting_approval": awaiting_approval,
			"confirmed_orders": confirmed,
			"pending_deliveries": pending_deliveries,
			"active_customers": active_customers,
			"active_dealers": active_dealers,
			"pending_dealers": pending_dealers,
			"pending_registrations": pending_registrations,
			"website_orders": channel_counts["Customer Portal"] + channel_counts["Dealer Portal"],
			"telegram_orders": channel_counts["Telegram"],
			"ai_processed_orders": ai_orders,
			"outstanding_receivables": round(outstanding_total, 2),
			"open_support_requests": open_support,
		},
		"channel_breakdown": [{"channel": k, "count": v} for k, v in channel_counts.items()],
		"sales_trend": [trend_map[k] for k in sorted(trend_map)][-30:],
		"recent_orders": [
			{
				"name": o.name,
				"customer_name": o.customer_name or o.customer,
				"transaction_date": str(o.transaction_date),
				"grand_total": flt(o.rounded_total or o.grand_total),
				"docstatus": o.docstatus,
				"status": o.status,
				"channel": _order_channel(o),
			}
			for o in reversed(orders[-8:])
		],
	}


@frappe.whitelist()
def list_orders(channel=None, status=None, search=None, page=1, page_size=15):
	require_portal_admin()
	frappe.has_permission("Sales Order", "read", throw=True)
	comp = commerce_config.company()
	filters = {"company": comp}
	if status == "draft":
		filters["docstatus"] = 0
	elif status == "submitted":
		filters["docstatus"] = 1
	elif status == "cancelled":
		filters["docstatus"] = 2

	rows = frappe.get_list(
		"Sales Order",
		filters=filters,
		fields=[
			"name",
			"customer",
			"customer_name",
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
			"custom_commerce_channel",
			"custom_commerce_request",
		],
		order_by="creation desc",
		limit_page_length=500,
	)
	out = []
	q = (search or "").strip().casefold()
	for r in rows:
		ch = _order_channel(r)
		if channel and ch != channel:
			continue
		if q and q not in f"{r.name} {r.customer} {r.customer_name} {r.po_no or ''}".casefold():
			continue
		out.append(
			{
				"name": r.name,
				"customer": r.customer,
				"customer_name": r.customer_name or r.customer,
				"transaction_date": str(r.transaction_date),
				"delivery_date": str(r.delivery_date),
				"currency": r.currency,
				"grand_total": flt(r.rounded_total or r.grand_total),
				"docstatus": r.docstatus,
				"status": r.status,
				"per_delivered": flt(r.per_delivered),
				"per_billed": flt(r.per_billed),
				"po_no": r.po_no or "",
				"channel": ch,
			}
		)
	page = max(1, int(page or 1))
	page_size = min(max(1, int(page_size or 15)), 50)
	total = len(out)
	total_pages = max(1, (total + page_size - 1) // page_size)
	cur = min(page, total_pages)
	start = (cur - 1) * page_size
	return {"orders": out[start : start + page_size], "total": total, "page": cur, "total_pages": total_pages}


@frappe.whitelist()
def get_order(order_name):
	require_portal_admin()
	doc = frappe.get_doc("Sales Order", order_name)
	doc.check_permission("read")
	return {
		"name": doc.name,
		"customer": doc.customer,
		"customer_name": doc.customer_name or doc.customer,
		"transaction_date": str(doc.transaction_date),
		"delivery_date": str(doc.delivery_date),
		"selling_price_list": doc.selling_price_list,
		"currency": doc.currency,
		"net_total": flt(doc.net_total),
		"total_taxes_and_charges": flt(doc.total_taxes_and_charges),
		"grand_total": flt(doc.rounded_total or doc.grand_total),
		"docstatus": doc.docstatus,
		"status": doc.status,
		"per_delivered": flt(doc.per_delivered),
		"per_billed": flt(doc.per_billed),
		"po_no": doc.po_no or "",
		"shipping_address": strip_html(doc.shipping_address or "").strip(),
		"terms": strip_html(doc.terms or "").strip(),
		"channel": _order_channel(doc),
		"commerce_request": doc.get("custom_commerce_request") or "",
		"items": [
			{
				"item_code": r.item_code,
				"item_name": r.item_name,
				"qty": flt(r.qty),
				"uom": r.uom,
				"rate": flt(r.rate),
				"amount": flt(r.amount),
				"delivered_qty": flt(r.delivered_qty),
			}
			for r in doc.items
		],
	}


@frappe.whitelist()
def order_action(order_name, action, reason=None):
	"""Approve/submit, cancel, or record revision request using standard ERPNext document permissions."""
	require_portal_admin()
	doc = frappe.get_doc("Sales Order", order_name)
	if action == "approve_submit":
		doc.check_permission("submit")
		if doc.docstatus != 0:
			frappe.throw("Only draft Sales Orders can be approved and submitted.")
		doc.submit()
		frappe.db.commit()
		return {"ok": True, "status": doc.status, "docstatus": doc.docstatus}
	if action == "cancel":
		doc.check_permission("cancel")
		if doc.docstatus != 1:
			frappe.throw("Only submitted Sales Orders can be cancelled.")
		doc.cancel()
		frappe.db.commit()
		return {"ok": True, "status": doc.status, "docstatus": doc.docstatus}
	if action == "request_revision":
		doc.check_permission("write")
		note = (reason or "").strip() or "Revision requested by sales team."
		doc.add_comment("Comment", text=frappe.utils.escape_html(note))
		frappe.db.commit()
		return {"ok": True, "status": doc.status, "docstatus": doc.docstatus}
	frappe.throw("Unsupported order action.")


@frappe.whitelist()
def list_customers(search=None, status=None, page=1, page_size=20):
	require_portal_admin()
	frappe.has_permission("Customer", "read", throw=True)
	rows = frappe.get_list(
		"Customer",
		filters={"customer_group": ["not in", list(DEALER_GROUPS)]},
		fields=[
			"name",
			"customer_name",
			"customer_type",
			"customer_group",
			"default_price_list",
			"mobile_no",
			"email_id",
			"disabled",
			"custom_telegram_user_id",
			"custom_portal_status",
			"custom_portal_type",
		],
		order_by="modified desc",
		limit_page_length=500,
	)
	q = (search or "").strip().casefold()
	out = []
	for r in rows:
		st = r.custom_portal_status or ("Suspended" if r.disabled else "Approved")
		if status and st != status:
			continue
		if q and q not in f"{r.name} {r.customer_name} {r.email_id or ''} {r.mobile_no or ''}".casefold():
			continue
		out.append({**r, "portal_status": st})

	page = max(1, int(page or 1))
	page_size = min(max(1, int(page_size or 20)), 50)
	total = len(out)
	total_pages = max(1, (total + page_size - 1) // page_size)
	cur = min(page, total_pages)
	start = (cur - 1) * page_size
	page_rows = out[start : start + page_size]
	page_names = [r["name"] for r in page_rows]
	pu_map = {}
	if page_names:
		for pu in frappe.get_all(
			"Portal User",
			filters={"parenttype": "Customer", "parent": ["in", page_names]},
			fields=["parent", "user"],
			limit_page_length=len(page_names) * 5,
		):
			pu_map.setdefault(pu.parent, []).append(pu.user)
	for r in page_rows:
		r["portal_users"] = pu_map.get(r["name"], [])
	return {"customers": page_rows, "total": total, "page": cur, "total_pages": total_pages}


@frappe.whitelist()
def update_customer_access(customer_name, portal_status=None, telegram_user_id=None, disabled=None):
	require_portal_admin()
	if portal_status in ("Approved", "Rejected"):
		frappe.throw(
			"Registration approvals and rejections must be performed in ERPNext Desk under Portal Registration."
		)
	doc = frappe.get_doc("Customer", customer_name)
	doc.check_permission("write")
	if portal_status == "Suspended":
		doc.custom_portal_status = "Suspended"
		doc.disabled = 1
	if disabled is not None:
		doc.disabled = int(disabled)
	if telegram_user_id is not None:
		doc.custom_telegram_user_id = telegram_user_id.strip() or None
	doc.save()

	if portal_status == "Suspended" or disabled is not None:
		frappe.has_permission("User", "write", throw=True)
		enabled_flag = 0 if (portal_status == "Suspended" or int(doc.disabled)) else 1
		if enabled_flag == 0 or doc.custom_portal_status == "Approved":
			for row in doc.portal_users:
				u = frappe.get_doc("User", row.user)
				if u.user_type == "Website User":
					u.enabled = enabled_flag
					u.save()
	frappe.db.commit()
	return {"ok": True, "customer": doc.name, "portal_status": doc.custom_portal_status}


@frappe.whitelist()
def list_dealers(search=None, status=None, page=1, page_size=20):
	require_portal_admin()
	frappe.has_permission("Customer", "read", throw=True)
	rows = frappe.get_list(
		"Customer",
		or_filters=[
			["customer_group", "in", list(DEALER_GROUPS)],
			["custom_portal_type", "=", "Dealer"],
		],
		fields=[
			"name",
			"customer_name",
			"customer_type",
			"customer_group",
			"default_price_list",
			"mobile_no",
			"email_id",
			"disabled",
			"custom_portal_status",
			"custom_telegram_user_id",
		],
		order_by="modified desc",
		limit_page_length=500,
	)
	q = (search or "").strip().casefold()
	out = []
	for r in rows:
		st = r.custom_portal_status or ("Suspended" if r.disabled else "Approved")
		if status and st != status:
			continue
		if q and q not in f"{r.name} {r.customer_name} {r.email_id or ''} {r.mobile_no or ''}".casefold():
			continue
		out.append({**r, "portal_status": st})

	price_lists = (
		frappe.get_list("Price List", filters={"enabled": 1, "selling": 1}, pluck="name")
		if frappe.has_permission("Price List", "read")
		else []
	)
	customer_groups = (
		frappe.get_list("Customer Group", filters={"is_group": 0}, pluck="name")
		if frappe.has_permission("Customer Group", "read")
		else []
	)
	page = max(1, int(page or 1))
	page_size = min(max(1, int(page_size or 20)), 50)
	total = len(out)
	total_pages = max(1, (total + page_size - 1) // page_size)
	cur = min(page, total_pages)
	start = (cur - 1) * page_size
	page_rows = out[start : start + page_size]
	page_names = [r["name"] for r in page_rows]
	pu_map = {}
	if page_names:
		for pu in frappe.get_all(
			"Portal User",
			filters={"parenttype": "Customer", "parent": ["in", page_names]},
			fields=["parent", "user"],
			limit_page_length=len(page_names) * 5,
		):
			pu_map.setdefault(pu.parent, []).append(pu.user)
	for r in page_rows:
		r["portal_users"] = pu_map.get(r["name"], [])
	return {
		"dealers": page_rows,
		"total": total,
		"page": cur,
		"total_pages": total_pages,
		"price_lists": price_lists,
		"customer_groups": customer_groups,
	}


@frappe.whitelist()
def manage_dealer(customer_name, action, customer_group=None, price_list=None):
	require_portal_admin()
	if action in ("approve", "reject"):
		frappe.throw(
			"Registration approvals and rejections must be performed in ERPNext Desk under Portal Registration."
		)
	doc = frappe.get_doc("Customer", customer_name)
	doc.check_permission("write")

	if action == "suspend":
		doc.custom_portal_status = "Suspended"
		doc.disabled = 1
	elif action == "update_commercial":
		if customer_group:
			doc.customer_group = customer_group
		if price_list:
			doc.default_price_list = price_list
	else:
		frappe.throw("Unsupported dealer action.")
	doc.save()

	if action == "suspend":
		frappe.has_permission("User", "write", throw=True)
		for row in doc.portal_users:
			u = frappe.get_doc("User", row.user)
			if u.user_type == "Website User":
				u.enabled = 0
				u.save()
	frappe.db.commit()
	return {"ok": True, "customer": doc.name, "portal_status": doc.custom_portal_status}


@frappe.whitelist()
def list_products(search=None, item_group=None, published=None, page=1, page_size=20):
	require_portal_admin()
	frappe.has_permission("Item", "read", throw=True)
	filters = {"disabled": 0, "is_sales_item": 1, "has_variants": 0}
	if item_group:
		filters["item_group"] = item_group
	if published in ("0", "1", 0, 1):
		filters["custom_website_published"] = int(published)

	rows = frappe.get_list(
		"Item",
		filters=filters,
		fields=[
			"name",
			"item_name",
			"item_group",
			"stock_uom",
			"image",
			"description",
			"custom_website_published",
			"custom_website_featured",
			"custom_public_description",
		],
		order_by="item_name asc",
		limit_page_length=1000,
	)
	q = (search or "").strip().casefold()
	if q:
		rows = [r for r in rows if q in f"{r.name} {r.item_name} {r.item_group}".casefold()]

	groups = sorted({r.item_group for r in rows if r.item_group})
	page = max(1, int(page or 1))
	page_size = min(max(1, int(page_size or 20)), 60)
	total = len(rows)
	total_pages = max(1, (total + page_size - 1) // page_size)
	cur = min(page, total_pages)
	start = (cur - 1) * page_size

	retail_pl = commerce_config.setting("public_price_list", "Standard Retail Selling")
	page_rows = rows[start : start + page_size]
	page_codes = [r.name for r in page_rows]
	price_map = {}
	if page_codes:
		for ip in frappe.get_all(
			"Item Price",
			filters={"item_code": ["in", page_codes], "price_list": ["in", [retail_pl, "Wholesale Selling"]], "selling": 1},
			fields=["item_code", "price_list", "price_list_rate"],
			limit_page_length=len(page_codes) * 4,
		):
			price_map[(ip.item_code, ip.price_list)] = ip.price_list_rate

	items_out = []
	for r in page_rows:
		retail_rate = price_map.get((r.name, retail_pl))
		wholesale_rate = price_map.get((r.name, "Wholesale Selling"))
		items_out.append(
			{
				"item_code": r.name,
				"item_name": r.item_name,
				"item_group": r.item_group,
				"stock_uom": r.stock_uom,
				"image": r.image,
				"published": int(r.custom_website_published or 0),
				"featured": int(r.custom_website_featured or 0),
				"public_description": r.custom_public_description or strip_html(r.description or "").strip(),
				"retail_rate": flt(retail_rate) if retail_rate else None,
				"wholesale_rate": flt(wholesale_rate) if wholesale_rate else None,
			}
		)
	return {
		"items": items_out,
		"total": total,
		"page": cur,
		"total_pages": total_pages,
		"item_groups": groups,
	}


@frappe.whitelist()
def update_product_visibility(item_code, published=None, featured=None, public_description=None):
	require_portal_admin()
	doc = frappe.get_doc("Item", item_code)
	doc.check_permission("write")
	if published is not None:
		doc.custom_website_published = 1 if int(published) else 0
	if featured is not None:
		doc.custom_website_featured = 1 if int(featured) else 0
	if public_description is not None:
		doc.custom_public_description = strip_html(public_description).strip()[:1000]
	doc.save()
	frappe.db.commit()
	return {"ok": True, "item_code": doc.name, "published": doc.custom_website_published, "featured": doc.custom_website_featured}


@frappe.whitelist()
def upload_product_image(item_code):
	require_portal_admin()
	doc = frappe.get_doc("Item", item_code)
	doc.check_permission("write")
	uploaded = frappe.request.files.get("file") if hasattr(frappe, "request") else None
	if not uploaded:
		frappe.throw("Please upload an image file.")
	filename = os.path.basename(uploaded.filename or "product.jpg")
	if not filename.casefold().endswith((".jpg", ".jpeg", ".png", ".webp")):
		frappe.throw("Only JPG, PNG, or WebP images are supported.")
	raw = uploaded.read()
	if not raw or len(raw) > 5 * 1024 * 1024:
		frappe.throw("Image must be 5 MB or smaller.")
	file_doc = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": filename[:120],
			"attached_to_doctype": "Item",
			"attached_to_name": doc.name,
			"content": raw,
			"is_private": 0,
		}
	).insert()
	doc.image = file_doc.file_url
	doc.save()
	frappe.db.commit()
	return {"ok": True, "image": doc.image}


@frappe.whitelist()
def telegram_overview():
	require_portal_admin()
	frappe.has_permission("AI Smart Order Entry", "read", throw=True)
	frappe.has_permission("Commerce Telegram Update", "read", throw=True)
	registered = frappe.get_list(
		"Customer",
		filters={"custom_telegram_user_id": ["is", "set"]},
		fields=["name", "customer_name", "customer_group", "disabled"],
		order_by="modified desc",
		limit_page_length=50,
	)
	entries = frappe.get_list(
		"AI Smart Order Entry",
		filters={"input_type": ["in", ["Text", "PDF", "Callback", "Voice"]]},
		fields=[
			"name",
			"customer",
			"input_type",
			"processing_status",
			"sales_order",
			"error_message",
			"creation",
			"processed_at",
		],
		order_by="creation desc",
		limit_page_length=25,
	)
	updates_summary = {
		status: frappe.db.count("Commerce Telegram Update", {"status": status})
		for status in ("Received", "Ready", "Sent", "Ignored")
	}
	failed_updates = frappe.get_list(
		"Commerce Telegram Update",
		filters={"error_code": ["is", "set"]},
		fields=["name", "status", "attempts", "error_code", "entry", "modified"],
		order_by="modified desc",
		limit_page_length=15,
	)
	return {
		"registered_customers": registered,
		"registered_count": len(registered),
		"recent_entries": entries,
		"updates_summary": updates_summary,
		"pending_confirmations": frappe.db.count("AI Smart Order Entry", {"processing_status": "Awaiting Confirmation"}),
		"generated_orders": frappe.db.count("AI Smart Order Entry", {"sales_order": ["is", "set"]}),
		"failed_updates": failed_updates,
	}


@frappe.whitelist()
def ai_activity(status=None, page=1, page_size=20):
	require_portal_admin()
	frappe.has_permission("AI Smart Order Entry", "read", throw=True)
	filters = {}
	if status:
		filters["processing_status"] = status
	rows = frappe.get_list(
		"AI Smart Order Entry",
		filters=filters,
		fields=[
			"name",
			"customer",
			"input_type",
			"processing_status",
			"sales_order",
			"customer_po_reference",
			"error_message",
			"created_at",
			"processed_at",
			"creation",
		],
		order_by="creation desc",
		limit_page_length=500,
	)
	page = max(1, int(page or 1))
	page_size = min(max(1, int(page_size or 20)), 50)
	total = len(rows)
	total_pages = max(1, (total + page_size - 1) // page_size)
	cur = min(page, total_pages)
	start = (cur - 1) * page_size
	page_rows = rows[start : start + page_size]

	counts_map = {}
	if page_rows:
		parent_names = [r.name for r in page_rows]
		for row in frappe.db.sql(
			"""
			SELECT
				parent,
				SUM(CASE WHEN matching_status='Matched' THEN 1 ELSE 0 END) AS matched,
				SUM(CASE WHEN matching_status='Unresolved' THEN 1 ELSE 0 END) AS unresolved
			FROM `tabAI Smart Order Item`
			WHERE parent IN %s
			GROUP BY parent
			""",
			(parent_names,),
			as_dict=True,
		):
			counts_map[row.parent] = row

	out = []
	for r in page_rows:
		item_counts = counts_map.get(r.name) or {}
		channel = "Web" if r.input_type in ("Web", "Web PDF") else "Telegram"
		out.append(
			{
				"name": r.name,
				"customer": r.customer or "Unverified",
				"channel": channel,
				"input_type": r.input_type or "Text",
				"processing_status": r.processing_status,
				"sales_order": r.sales_order or "",
				"po_reference": r.customer_po_reference or "",
				"matched_count": int(item_counts.get("matched") or 0),
				"unresolved_count": int(item_counts.get("unresolved") or 0),
				"error_message": r.error_message or "",
				"created_at": str(r.created_at or r.creation),
				"processed_at": str(r.processed_at or ""),
			}
		)
	return {"activities": out, "total": total, "page": cur, "total_pages": total_pages}


@frappe.whitelist()
def retry_ai_request(entry_name):
	"""Idempotently requeue an eligible failed AI request without risking duplicate Sales Orders."""
	require_portal_admin()
	entry = frappe.get_doc("AI Smart Order Entry", entry_name)
	entry.check_permission("write")
	if entry.sales_order:
		frappe.throw("A Sales Order already exists for this request. Retry is not permitted.")
	if entry.processing_status not in ("Error", "Open"):
		frappe.throw("Only failed or open requests without a Sales Order can be retried.")
	update_name = frappe.db.get_value("Commerce Telegram Update", {"entry": entry.name}, "name")
	if not update_name:
		frappe.throw("No queued Telegram update record is linked to this request.")
	upd = frappe.get_doc("Commerce Telegram Update", update_name)
	upd.check_permission("write")
	upd.status = "Received"
	upd.attempts = 0
	upd.next_attempt = now_datetime()
	upd.error_code = None
	upd.save()
	entry.error_message = None
	entry.processing_status = "Open"
	entry.save()
	frappe.db.commit()
	return {"ok": True, "entry": entry.name, "update": upd.name}


@frappe.whitelist()
def list_support(status=None, page=1, page_size=15):
	require_portal_admin()
	frappe.has_permission("Issue", "read", throw=True)
	filters = {}
	if status:
		filters["status"] = status
	rows = frappe.get_list(
		"Issue",
		filters=filters,
		fields=["name", "subject", "customer", "issue_type", "status", "priority", "description", "creation", "modified"],
		order_by="creation desc",
		limit_page_length=300,
	)
	page = max(1, int(page or 1))
	page_size = min(max(1, int(page_size or 15)), 50)
	total = len(rows)
	total_pages = max(1, (total + page_size - 1) // page_size)
	cur = min(page, total_pages)
	start = (cur - 1) * page_size
	return {"issues": rows[start : start + page_size], "total": total, "page": cur, "total_pages": total_pages}


@frappe.whitelist()
def update_support(issue_name, status=None, reply_note=None):
	require_portal_admin()
	doc = frappe.get_doc("Issue", issue_name)
	doc.check_permission("write")
	if status in ("Open", "Replied", "On Hold", "Resolved", "Closed"):
		doc.status = status
	if reply_note:
		doc.add_comment("Comment", text=frappe.utils.escape_html(reply_note.strip()[:2000]))
	doc.save()
	frappe.db.commit()
	return {"ok": True, "issue": doc.name, "status": doc.status}


@frappe.whitelist()
def admin_settings():
	require_portal_admin()
	return {
		"company": commerce_config.company(),
		"public_price_list": commerce_config.setting("public_price_list"),
		"warehouses": commerce_config.setting("warehouses"),
		"gemini_model": commerce_config.setting("gemini_model", "gemini-3.5-flash-lite"),
		"retention_days": commerce_config.setting("retention_days", 30),
		"telegram_configured": bool(commerce_config.setting("telegram_bot_token")),
		"gemini_configured": bool(commerce_config.setting("gemini_api_key")),
	}

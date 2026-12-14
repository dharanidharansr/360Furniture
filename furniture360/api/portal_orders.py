"""Portal cart, checkout, draft Sales Order creation, PDF PO upload, orders, invoices, and support."""

import base64
import json
import os
import secrets

import frappe
from frappe.utils import add_to_date, flt, get_datetime, getdate, now_datetime, strip_html, today

from furniture360.api import ai_order
from furniture360.api import erp_queries as erp
from furniture360.api.portal_auth import require_portal_customer, run_as_commerce


def _web_entry(customer, user, create=True):
	web_uid = f"web:{customer}"
	rows = frappe.get_list(
		"AI Smart Order Entry",
		filters={
			"customer": customer,
			"telegram_user_id": web_uid,
			"processing_status": ["in", ["Open", "Awaiting Confirmation"]],
		},
		pluck="name",
		order_by="creation desc",
		limit_page_length=1,
	)
	if rows:
		return frappe.get_doc("AI Smart Order Entry", rows[0])
	if not create:
		return None
	return frappe.get_doc(
		{
			"doctype": "AI Smart Order Entry",
			"customer": customer,
			"telegram_user_id": web_uid,
			"telegram_chat_id": str(user)[:140],
			"input_type": "Web",
			"processing_status": "Open",
			"created_at": now_datetime(),
		}
	).insert()


def _invalidate_web_entry(entry):
	entry.confirmation_reference = None
	entry.confirmation_expires = None
	entry.summary_snapshot = None
	if entry.processing_status == "Awaiting Confirmation":
		entry.processing_status = "Open"


def _serialize_cart(entry, customer):
	if not entry or not entry.items:
		return {
			"items": [],
			"subtotal": 0.0,
			"currency": "INR",
			"delivery_date": str(entry.requested_delivery_date or "") if entry else "",
			"po_reference": (entry.customer_po_reference or "") if entry else "",
		}
	items_out = []
	subtotal = 0.0
	currency = "INR"
	for row in entry.items:
		if not row.item_code or not row.quantity:
			continue
		try:
			detail = erp.product_detail(row.item_code, customer=customer, quantity=row.quantity, uom=row.uom)
			rate = flt(detail["rate"] or 0)
			amount = flt(rate * flt(row.quantity), 2)
			currency = detail["currency"]
			uom = detail["uom"]
			availability = detail["availability"]
			available_qty = detail["available_qty"]
			image = detail["image"]
		except frappe.ValidationError, frappe.DoesNotExistError:
			rate = flt(row.rate or 0)
			amount = flt(rate * flt(row.quantity), 2)
			uom = row.uom or "Nos"
			availability = "unknown"
			available_qty = None
			image = None
		row.rate = rate
		row.amount = amount
		subtotal += amount
		items_out.append(
			{
				"item_code": row.item_code,
				"item_name": row.item_name or row.item_code,
				"quantity": flt(row.quantity),
				"uom": uom,
				"rate": rate,
				"amount": amount,
				"currency": currency,
				"availability": availability,
				"available_qty": available_qty,
				"image": image,
				"requested_rate": flt(row.requested_rate) if row.has_requested_rate else None,
				"has_requested_rate": bool(row.has_requested_rate),
			}
		)
	state = json.loads(entry.conversation_state or "{}")
	checkout = state.get("checkout") or {}
	return {
		"entry_name": entry.name,
		"items": items_out,
		"subtotal": flt(subtotal, 2),
		"currency": currency,
		"delivery_date": str(entry.requested_delivery_date or ""),
		"po_reference": entry.customer_po_reference or "",
		"instructions": checkout.get("instructions") or "",
		"shipping_address_name": checkout.get("shipping_address_name") or "",
	}


@frappe.whitelist()
def get_cart():
	ctx = require_portal_customer()

	def _run():
		entry = _web_entry(ctx["customer"], ctx["user"], create=False)
		return _serialize_cart(entry, ctx["customer"])

	return run_as_commerce(_run)


@frappe.whitelist()
def add_to_cart(item_code, quantity=1, uom=None):
	ctx = require_portal_customer()
	qty = flt(quantity or 1)
	if not 0 < qty <= 10000:
		frappe.throw("Quantity must be between 1 and 10,000.")

	def _run():
		detail = erp.product_detail(
			item_code, customer=ctx["customer"], quantity=qty, uom=uom or None, published_only=(ctx["role"] == "customer")
		)
		entry = _web_entry(ctx["customer"], ctx["user"], create=True)
		_invalidate_web_entry(entry)
		existing = next(
			(r for r in entry.items if r.item_code == detail["item_code"] and (r.uom or detail["uom"]) == detail["uom"]),
			None,
		)
		if existing:
			new_qty = flt(existing.quantity) + qty
			if new_qty > 10000:
				frappe.throw("Total quantity for an item cannot exceed 10,000.")
			existing.quantity = new_qty
		else:
			if len(entry.items) >= 40:
				frappe.throw("Please limit an order request to 40 product lines.")
			entry.append(
				"items",
				{
					"original_product_description": detail["item_name"],
					"item_code": detail["item_code"],
					"item_name": detail["item_name"],
					"quantity": qty,
					"uom": detail["uom"],
					"rate": detail["rate"] or 0,
					"amount": detail["amount"] or 0,
					"matching_status": "Matched",
				},
			)
		entry.save()
		frappe.db.commit()
		return _serialize_cart(entry, ctx["customer"])

	return run_as_commerce(_run)


@frappe.whitelist()
def update_cart_item(item_code, quantity, uom=None):
	ctx = require_portal_customer()
	qty = flt(quantity)
	if qty < 0 or qty > 10000:
		frappe.throw("Quantity must be between 0 and 10,000.")

	def _run():
		entry = _web_entry(ctx["customer"], ctx["user"], create=False)
		if not entry:
			return _serialize_cart(None, ctx["customer"])
		_invalidate_web_entry(entry)
		target = next(
			(r for r in entry.items if r.item_code == item_code and (not uom or r.uom == uom)),
			None,
		)
		if target:
			if qty == 0:
				entry.remove(target)
			else:
				target.quantity = qty
		entry.save()
		frappe.db.commit()
		return _serialize_cart(entry, ctx["customer"])

	return run_as_commerce(_run)


@frappe.whitelist()
def bulk_set_cart(items_json, replace=1):
	"""Bulk set/merge cart lines for Dealer Bulk Order Entry or PO review."""
	ctx = require_portal_customer()
	raw_items = json.loads(items_json) if isinstance(items_json, str) else (items_json or [])
	if not isinstance(raw_items, list) or len(raw_items) > 40:
		frappe.throw("Provide between 1 and 40 product lines.")

	def _run():
		entry = _web_entry(ctx["customer"], ctx["user"], create=True)
		_invalidate_web_entry(entry)
		if int(replace or 0):
			entry.set("items", [])
		for line in raw_items:
			code = (line.get("item_code") or "").strip()
			qty = flt(line.get("quantity") or 0)
			if not code or qty <= 0 or qty > 10000:
				frappe.throw(f"Invalid item code or quantity for '{code or 'blank'}'.")
			uom = (line.get("uom") or "").strip() or None
			detail = erp.product_detail(
				code, customer=ctx["customer"], quantity=qty, uom=uom, published_only=(ctx["role"] == "customer")
			)
			existing = next(
				(r for r in entry.items if r.item_code == detail["item_code"] and (r.uom or detail["uom"]) == detail["uom"]),
				None,
			)
			req_rate = line.get("requested_rate")
			if existing:
				existing.quantity = min(10000.0, flt(existing.quantity) + qty)
				if req_rate is not None:
					existing.requested_rate = flt(req_rate)
					existing.has_requested_rate = 1
			else:
				entry.append(
					"items",
					{
						"original_product_description": line.get("original_product_description") or detail["item_name"],
						"item_code": detail["item_code"],
						"item_name": detail["item_name"],
						"quantity": qty,
						"uom": detail["uom"],
						"rate": detail["rate"] or 0,
						"amount": detail["amount"] or 0,
						"requested_rate": flt(req_rate) if req_rate is not None else 0,
						"has_requested_rate": 1 if req_rate is not None else 0,
						"matching_status": "Matched",
					},
				)
		entry.save()
		frappe.db.commit()
		return _serialize_cart(entry, ctx["customer"])

	return run_as_commerce(_run)


@frappe.whitelist()
def clear_cart():
	ctx = require_portal_customer()

	def _run():
		entry = _web_entry(ctx["customer"], ctx["user"], create=False)
		if entry:
			_invalidate_web_entry(entry)
			entry.set("items", [])
			entry.customer_po_reference = None
			entry.requested_delivery_date = None
			entry.save()
			frappe.db.commit()
		return _serialize_cart(entry, ctx["customer"])

	return run_as_commerce(_run)


def _apply_checkout_fields(entry, customer, delivery_date, shipping_address_name, po_reference, instructions, new_address_text, po_date=None):
	if not delivery_date or getdate(delivery_date) < getdate(today()):
		frappe.throw("Requested delivery date must be today or in the future.")
	if shipping_address_name:
		erp.verify_customer_address(customer, shipping_address_name)
	state = json.loads(entry.conversation_state or "{}")
	checkout = state.get("checkout") or {}
	checkout["shipping_address_name"] = shipping_address_name or ""
	checkout["instructions"] = (instructions or "").strip()[:1000]
	checkout["new_address_text"] = (new_address_text or "").strip()[:500]
	state["checkout"] = checkout
	if po_date:
		if getdate(po_date) > getdate(today()):
			frappe.throw("PO date cannot be in the future.")
		state["po_date"] = str(po_date)
	entry.conversation_state = json.dumps(state, ensure_ascii=False, default=str)
	entry.requested_delivery_date = str(getdate(delivery_date))
	entry.customer_po_reference = (po_reference or "").strip()[:140] or None


def _build_summary_payload(entry, doc, snap_data):
	stock_map = snap_data.get("stock") or {}
	items_out = []
	for row in doc.items:
		available = stock_map.get(row.item_code)
		stock_warning = None
		if available is None:
			stock_warning = "Availability to be confirmed by our sales team."
		elif available < flt(row.qty) * flt(row.conversion_factor or 1):
			stock_warning = f"Only {available:g} {row.stock_uom} currently available; sales review required."
		src = next((r for r in entry.items if r.item_code == row.item_code and r.uom == row.uom), None)
		discrepancy = None
		if src and src.has_requested_rate and abs(flt(src.requested_rate) - flt(row.rate)) > 0.005:
			discrepancy = {
				"requested_rate": flt(src.requested_rate),
				"authorised_rate": flt(row.rate),
			}
		items_out.append(
			{
				"item_code": row.item_code,
				"item_name": row.item_name,
				"qty": flt(row.qty),
				"uom": row.uom,
				"rate": flt(row.rate),
				"amount": flt(row.amount),
				"available_qty": available,
				"stock_warning": stock_warning,
				"price_discrepancy": discrepancy,
			}
		)
	return {
		"entry_name": entry.name,
		"confirmation_token": entry.confirmation_reference,
		"customer": doc.customer,
		"customer_name": doc.customer_name or doc.customer,
		"delivery_date": str(doc.delivery_date),
		"shipping_address": strip_html(doc.shipping_address or "").strip(),
		"po_no": doc.po_no or "",
		"terms": strip_html(doc.terms or "").strip(),
		"currency": doc.currency,
		"net_total": flt(doc.net_total),
		"discount_amount": flt(doc.discount_amount),
		"taxes": [
			{
				"description": strip_html(t.description or "Tax"),
				"tax_amount": flt(t.tax_amount),
			}
			for t in doc.taxes
		],
		"total_taxes_and_charges": flt(doc.total_taxes_and_charges),
		"grand_total": flt(doc.rounded_total or doc.grand_total),
		"items": items_out,
	}


@frappe.whitelist()
def preview_checkout(
	delivery_date,
	shipping_address_name=None,
	po_reference=None,
	instructions=None,
	new_address_text=None,
	po_date=None,
):
	ctx = require_portal_customer()

	def _run():
		entry = _web_entry(ctx["customer"], ctx["user"], create=False)
		if not entry or not entry.items:
			frappe.throw("Your cart is empty.")
		_apply_checkout_fields(
			entry,
			ctx["customer"],
			delivery_date,
			shipping_address_name,
			po_reference,
			instructions,
			new_address_text,
			po_date=po_date,
		)
		doc = erp.preview(entry)
		entry.summary_snapshot = erp.snapshot(doc)
		entry.confirmation_reference = secrets.token_hex(8)
		entry.confirmation_expires = add_to_date(now_datetime(), minutes=30)
		entry.processing_status = "Awaiting Confirmation"
		entry.save()
		frappe.db.commit()
		return _build_summary_payload(entry, doc, json.loads(entry.summary_snapshot))

	return run_as_commerce(_run)


@frappe.whitelist()
def confirm_checkout(confirmation_token):
	ctx = require_portal_customer()
	if not confirmation_token:
		frappe.throw("Missing confirmation token.")

	def _run():
		entry = _web_entry(ctx["customer"], ctx["user"], create=False)
		if not entry:
			# Check if recently ordered with same confirmation token (idempotent replay)
			recent = frappe.get_list(
				"AI Smart Order Entry",
				filters={"customer": ctx["customer"], "confirmation_reference": confirmation_token},
				pluck="name",
				limit_page_length=1,
			)
			if recent:
				old = frappe.get_doc("AI Smart Order Entry", recent[0])
				if old.sales_order:
					return {"sales_order": old.sales_order, "status": "Awaiting Sales Team Approval", "duplicate_prevented": True}
			frappe.throw("Order session expired. Please review your cart again.")

		frappe.db.get_value("AI Smart Order Entry", entry.name, "name", for_update=True)
		entry.reload()
		if entry.sales_order:
			return {"sales_order": entry.sales_order, "status": "Awaiting Sales Team Approval", "duplicate_prevented": True}
		if confirmation_token != entry.confirmation_reference:
			frappe.throw("This order summary is no longer current. Please preview checkout again.")
		if entry.processing_status != "Awaiting Confirmation" or not entry.summary_snapshot:
			frappe.throw("Please review your order summary before confirming.")
		if get_datetime(entry.confirmation_expires) < now_datetime():
			frappe.throw("Order summary expired. Please review your order again.")

		frappe.db.get_value("Customer", ctx["customer"], ["name", "disabled"], as_dict=True, for_update=True)
		doc = erp.preview(entry)
		if erp.snapshot(doc) != entry.summary_snapshot:
			entry.summary_snapshot = erp.snapshot(doc)
			entry.confirmation_reference = secrets.token_hex(8)
			entry.confirmation_expires = add_to_date(now_datetime(), minutes=30)
			entry.save()
			frappe.db.commit()
			return {
				"requires_reconfirmation": True,
				"summary": _build_summary_payload(entry, doc, json.loads(entry.summary_snapshot)),
				"message": "Pricing or stock availability updated. Please review and confirm the revised summary.",
			}

		key = erp.po_key(ctx["customer"], entry.customer_po_reference)
		if key:
			existing = frappe.db.get_value("Sales Order", {"custom_commerce_po_key": key}, "name")
			if not existing:
				previous = frappe.get_list(
					"Sales Order",
					filters={
						"customer": ctx["customer"],
						"company": doc.company,
						"docstatus": ["<", 2],
						"po_no": ["is", "set"],
					},
					fields=["name", "po_no"],
					limit_page_length=0,
				)
				existing = next((r.name for r in previous if erp.po_key(ctx["customer"], r.po_no) == key), None)
			if existing:
				frappe.throw(f"PO reference already exists on {existing}. Another order was not created.")

		doc.custom_commerce_request = entry.name
		doc.custom_commerce_po_key = key
		doc.custom_commerce_channel = "Dealer Portal" if ctx["role"] == "dealer" else "Customer Portal"
		doc.insert()  # Always draft (docstatus=0); never auto-submit.
		if erp.snapshot(doc) != entry.summary_snapshot:
			frappe.throw("Calculated totals changed during ERPNext validation. Please review again.")

		entry.sales_order = doc.name
		entry.processing_status = "Ordered"
		entry.processed_at = now_datetime()
		entry.save()
		frappe.db.commit()
		return {
			"sales_order": doc.name,
			"grand_total": flt(doc.rounded_total or doc.grand_total),
			"currency": doc.currency,
			"delivery_date": str(doc.delivery_date),
			"status": "Awaiting Sales Team Approval",
		}

	return run_as_commerce(_run)


@frappe.whitelist()
def extract_dealer_po():
	"""Extract a Purchase Order PDF uploaded by an authenticated Dealer using shared Gemini AI."""
	ctx = require_portal_customer(dealer_only=True)
	uploaded = frappe.request.files.get("file") if hasattr(frappe, "request") else None
	if not uploaded:
		frappe.throw("Please upload a PDF Purchase Order file.")
	filename = os.path.basename(uploaded.filename or "purchase_order.pdf")
	if not filename.casefold().endswith(".pdf"):
		frappe.throw("Only PDF files are accepted.")
	pdf_bytes = uploaded.read()
	ai_order.validate_pdf(pdf_bytes)

	def _run():
		entry = frappe.get_doc(
			{
				"doctype": "AI Smart Order Entry",
				"customer": ctx["customer"],
				"telegram_user_id": f"web:{ctx['customer']}",
				"telegram_chat_id": str(ctx["user"])[:140],
				"input_type": "Web PDF",
				"processing_status": "Open",
				"created_at": now_datetime(),
			}
		).insert()
		file_doc = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": filename[:120],
				"attached_to_doctype": "AI Smart Order Entry",
				"attached_to_name": entry.name,
				"content": pdf_bytes,
				"is_private": 1,
			}
		).insert()
		request = ai_order.extract_pdf(pdf_bytes, {"channel": "dealer_portal", "customer": ctx["customer_name"]})
		entry.attachment = file_doc.file_url
		entry.extracted_information = request.model_dump_json()
		entry.customer_po_reference = (request.po_reference or "")[:140] or None
		if request.delivery_date and request.delivery_date >= getdate(today()):
			entry.requested_delivery_date = str(request.delivery_date)

		parsed_items = []
		for line in request.items[:25]:
			matches = erp.find_products(line.description, limit=5, customer=ctx["customer"]) if line.description else []
			matched_code = matches[0].name if len(matches) == 1 else None
			candidates = [
				{
					"item_code": m.get("item_code") or m.get("name"),
					"item_name": m.get("item_name"),
				}
				for m in matches
			]
			authorised_rate = None
			currency = "INR"
			uom = line.uom or "Nos"
			item_name = line.description
			if matched_code:
				detail = erp.product_detail(matched_code, customer=ctx["customer"], quantity=line.quantity or 1, uom=line.uom)
				authorised_rate = detail["rate"]
				currency = detail["currency"]
				uom = detail["uom"]
				item_name = detail["item_name"]
			discrepancy = (
				line.requested_rate is not None
				and authorised_rate is not None
				and abs(flt(line.requested_rate) - flt(authorised_rate)) > 0.005
			)
			parsed_items.append(
				{
					"original_description": line.description,
					"item_code": matched_code,
					"item_name": item_name,
					"quantity": flt(line.quantity or 1),
					"uom": uom,
					"requested_rate": line.requested_rate,
					"authorised_rate": authorised_rate,
					"currency": currency,
					"price_discrepancy": discrepancy,
					"matching_status": "Matched" if matched_code else "Unresolved",
					"candidates": candidates,
				}
			)
		entry.save()
		frappe.db.commit()
		return {
			"po_entry_name": entry.name,
			"document_customer": request.document_customer or "",
			"po_reference": request.po_reference or "",
			"po_date": str(request.po_date) if request.po_date else "",
			"delivery_date": str(request.delivery_date) if request.delivery_date else "",
			"instructions": request.instructions or "",
			"clarification": request.clarification or "",
			"items": parsed_items,
		}

	return run_as_commerce(_run)


@frappe.whitelist()
def list_orders(status_filter="all", page=1, page_size=10):
	ctx = require_portal_customer()
	return run_as_commerce(
		erp.orders,
		ctx["customer"],
		status_filter=status_filter or "all",
		page=max(1, int(page or 1)),
		page_size=min(max(1, int(page_size or 10)), 50),
	)


@frappe.whitelist()
def get_order(order_name):
	ctx = require_portal_customer()

	def _run():
		detail = erp.order_detail(ctx["customer"], order_name)
		tracking = erp.order_tracking(ctx["customer"], order_name)
		return {"order": detail, "tracking": tracking}

	return run_as_commerce(_run)


@frappe.whitelist()
def repeat_order(order_name):
	ctx = require_portal_customer()

	def _run():
		eligible, skipped = erp.repeat_order_items(ctx["customer"], order_name)
		if not eligible:
			frappe.throw("None of the products from this order are currently available for sale.")
		entry = _web_entry(ctx["customer"], ctx["user"], create=True)
		_invalidate_web_entry(entry)
		entry.set("items", [])
		for r in eligible[:40]:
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
		entry.save()
		frappe.db.commit()
		return {"cart": _serialize_cart(entry, ctx["customer"]), "skipped": skipped}

	return run_as_commerce(_run)


@frappe.whitelist()
def list_invoices(page=1, page_size=10):
	ctx = require_portal_customer()
	return run_as_commerce(
		erp.invoices_page,
		ctx["customer"],
		page=max(1, int(page or 1)),
		page_size=min(max(1, int(page_size or 10)), 50),
	)


@frappe.whitelist()
def get_invoice_pdf(invoice_name):
	ctx = require_portal_customer()

	def _run():
		pdf_bytes = erp.invoice_pdf(ctx["customer"], invoice_name)
		return {
			"filename": f"{invoice_name}.pdf",
			"content_base64": base64.b64encode(pdf_bytes).decode("ascii"),
		}

	return run_as_commerce(_run)


@frappe.whitelist()
def get_outstanding():
	ctx = require_portal_customer()

	def _run():
		summary = erp.outstanding_summary(ctx["customer"])
		credit = erp.customer_credit_limit(ctx["customer"]) if ctx["role"] == "dealer" else None
		payments = erp.payment_history(ctx["customer"], limit=20)
		return {
			"balances": summary["balances"],
			"invoices": summary["invoices"],
			"credit_limit": credit,
			"payments": payments,
		}

	return run_as_commerce(_run)


@frappe.whitelist()
def list_support_requests():
	ctx = require_portal_customer()

	def _run():
		return frappe.get_list(
			"Issue",
			filters={"customer": ctx["customer"]},
			fields=["name", "subject", "issue_type", "status", "priority", "creation", "modified"],
			order_by="creation desc",
			limit_page_length=30,
		)

	return run_as_commerce(_run)


@frappe.whitelist()
def create_support_request(category, details, reference=None):
	ctx = require_portal_customer()
	allowed_categories = {
		"Product Enquiry",
		"Delivery Enquiry",
		"Damaged Product",
		"Cancellation Request",
		"Billing Enquiry",
		"Other Enquiry",
	}
	cat = category if category in allowed_categories else "Other Enquiry"
	clean_details = (details or "").strip()[:3000]
	if len(clean_details) < 5:
		frappe.throw("Please provide details for your enquiry.")

	def _run():
		issue_id = erp.support_record(
			ctx["customer"],
			cat,
			clean_details,
			reference=(reference or "").strip() or None,
			event_name="portal",
		)
		frappe.db.commit()
		return {"issue": issue_id, "category": cat}

	return run_as_commerce(_run)

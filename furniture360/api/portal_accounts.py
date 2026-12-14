"""Customer and Dealer dashboards, profiles, and validated address management."""

import re

import frappe

from furniture360.api import erp_queries as erp
from furniture360.api.portal_auth import require_portal_customer, run_as_commerce
from furniture360.api.portal_orders import _serialize_cart, _web_entry


@frappe.whitelist()
def get_dashboard():
	ctx = require_portal_customer()
	customer = ctx["customer"]

	def _run():
		profile = erp.customer_profile(customer)
		orders_data = erp.orders(customer, status_filter="all", page=1, page_size=5)
		pending_orders = erp.orders(customer, status_filter="pending_delivery", page=1, page_size=5)
		invoices_data = erp.invoices_page(customer, page=1, page_size=5)
		outstanding = erp.outstanding_summary(customer)
		credit = erp.customer_credit_limit(customer) if ctx["role"] == "dealer" else None
		entry = _web_entry(customer, ctx["user"], create=False)
		cart = _serialize_cart(entry, customer)
		featured_res = erp.category_products(
			customer=customer,
			page=1,
			page_size=4,
			published_only=(ctx["role"] == "customer"),
			featured_only=(ctx["role"] == "customer"),
		)
		all_orders = erp.orders(customer, status_filter="all", page=1, page_size=200)["orders"]
		total_order_value = sum(float(o.get("display_total") or 0) for o in all_orders if o.get("docstatus") != 2)
		return {
			"role": ctx["role"],
			"profile": profile,
			"total_order_value": round(total_order_value, 2),
			"total_orders": len(all_orders),
			"recent_orders": orders_data["orders"],
			"pending_deliveries": pending_orders["orders"],
			"pending_delivery_count": pending_orders["total"],
			"recent_invoices": invoices_data["invoices"],
			"outstanding": outstanding,
			"credit_limit": credit,
			"cart": cart,
			"recommended_products": featured_res["items"],
		}

	return run_as_commerce(_run)


@frappe.whitelist()
def get_profile():
	ctx = require_portal_customer()

	def _run():
		profile = erp.customer_profile(ctx["customer"])
		pl = erp.price_list(ctx["customer"])
		credit = erp.customer_credit_limit(ctx["customer"]) if ctx["role"] == "dealer" else None
		return {
			"role": ctx["role"],
			"user": ctx["user"],
			"profile": profile,
			"assigned_price_list": pl.name if ctx["role"] == "dealer" else None,
			"credit_limit": credit,
		}

	return run_as_commerce(_run)


@frappe.whitelist()
def update_profile(mobile_no=None, preferred_language=None):
	ctx = require_portal_customer()
	lang = preferred_language if preferred_language in ("en", "ta", "tanglish") else None
	phone = " ".join((mobile_no or "").split())[:30] if mobile_no is not None else None
	if phone is not None and phone and not re.search(r"\d{7,15}", re.sub(r"\D", "", phone)):
		frappe.throw("Please enter a valid phone number.")

	# Only safe non-commercial fields (mobile_no, preferred_language) may be self-updated.
	prev = frappe.session.user
	try:
		frappe.set_user("Administrator")
		cust = frappe.get_doc("Customer", ctx["customer"])
		if lang:
			cust.custom_preferred_language = lang
		if phone is not None and ctx["role"] == "customer":
			cust.mobile_no = phone
		cust.save(ignore_permissions=True)
		frappe.db.commit()
	finally:
		frappe.set_user(prev)

	return get_profile()


@frappe.whitelist()
def add_address(address_title, address_line1, city, state, pincode, country="India", address_line2=None, phone=None):
	ctx = require_portal_customer()
	title = " ".join((address_title or "").split())[:140]
	line1 = " ".join((address_line1 or "").split())[:200]
	city = " ".join((city or "").split())[:100]
	state = " ".join((state or "").split())[:100]
	pin = str(pincode or "").strip()
	if len(title) < 2 or len(line1) < 4 or len(city) < 2 or len(state) < 2:
		frappe.throw("Please fill in address title, street address, city, and state.")
	if not re.fullmatch(r"\d{6}", pin):
		frappe.throw("Please enter a valid 6-digit pincode.")

	# Dealers must have sensitive business/billing address changes verified by staff.
	if ctx["role"] == "dealer":
		details = (
			f"Dealer Address Change / Addition Request:\n"
			f"Title: {title}\nAddress: {line1}"
			+ (f", {address_line2.strip()}" if address_line2 else "")
			+ f"\nCity/State/Pincode: {city}, {state} - {pin}\nPhone: {phone or 'N/A'}"
		)

		def _req():
			issue_id = erp.support_record(ctx["customer"], "Other Enquiry", details, event_name="dealer_address")
			frappe.db.commit()
			return {"pending_approval": True, "issue": issue_id}

		return run_as_commerce(_req)

	prev = frappe.session.user
	try:
		frappe.set_user("Administrator")
		addr = frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": title,
				"address_type": "Shipping",
				"address_line1": line1,
				"address_line2": (address_line2 or "").strip()[:200],
				"city": city,
				"state": state,
				"pincode": pin,
				"country": (country or "India").strip()[:80],
				"phone": (phone or "").strip()[:30],
				"is_shipping_address": 1,
			}
		)
		addr.append("links", {"link_doctype": "Customer", "link_name": ctx["customer"]})
		addr.insert(ignore_permissions=True)
		frappe.db.commit()
		return {"pending_approval": False, "address": addr.name}
	finally:
		frappe.set_user(prev)

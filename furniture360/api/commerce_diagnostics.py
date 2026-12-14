"""Read-only local diagnostics; prints no credentials or private customer content."""

import frappe

from furniture360.api import erp_queries as erp


def inspect():
	print(
		"DocTypes:",
		[
			frappe.db.exists("DocType", d)
			for d in ("AI Smart Order Entry", "AI Smart Order Item", "Commerce Telegram Update")
		],
	)
	print("Standard methods:", frappe.get_meta("Sales Order").has_field("custom_commerce_request"))
	print("Companies:", frappe.get_all("Company", fields=["name", "default_currency"]))
	print("Stocks:", frappe.get_all("Bin", fields=["warehouse", "actual_qty"], limit_page_length=8))
	print(
		"Submitted orders/invoices:",
		frappe.db.count("Sales Order", {"docstatus": 1}),
		frappe.db.count("Sales Invoice", {"docstatus": 1}),
	)
	print("Tax templates:", frappe.get_all("Sales Taxes and Charges Template", pluck="name"))


def smoke():
	frappe.conf.commerce_public_price_list = "Standard Retail Selling"
	frappe.conf.commerce_warehouses = ["Stores - F360", "Finished Goods - F360"]
	customer = frappe.db.get_value("Customer", {"default_price_list": "Wholesale Selling"}, "name")
	code = erp.find_products("teak dining chair")[0].name
	print("Public quote:", erp.quote(code))
	print("Customer quote:", erp.quote(code, customer))
	print("Stock:", erp.stock(code))
	entry = frappe.get_doc(
		{
			"doctype": "AI Smart Order Entry",
			"customer": customer,
			"requested_delivery_date": frappe.utils.add_days(frappe.utils.today(), 7),
			"items": [{"item_code": code, "quantity": 2, "uom": "Nos"}],
		}
	)
	doc = erp.preview(entry)
	print("Preview:", doc.doctype, doc.docstatus, doc.currency, doc.grand_total, len(doc.taxes))


def readiness():
	from furniture360.api.commerce_config import integration_user, setting

	print("Credentials present:", {k: bool(setting(k)) for k in ("telegram_bot_token", "gemini_api_key")})
	print("Test user rolled back:", not bool(frappe.db.exists("User", "commerce-test@example.com")))
	print(
		"Persisted request/update counts:",
		frappe.db.count("AI Smart Order Entry"),
		frappe.db.count("Commerce Telegram Update"),
	)
	print("Approved public prices:", setting("public_price_list"))
	print("Approved saleable warehouses:", setting("warehouses"))
	previous = frappe.session.user
	try:
		integration_user()
		print(
			"Integration permissions:",
			{
				"create_sales_order": bool(frappe.has_permission("Sales Order", "create")),
				"submit_sales_order": bool(frappe.has_permission("Sales Order", "submit")),
				"write_customer": bool(frappe.has_permission("Customer", "write")),
				"print_invoice": bool(frappe.has_permission("Sales Invoice", "print")),
			},
		)
	finally:
		frappe.set_user(previous)

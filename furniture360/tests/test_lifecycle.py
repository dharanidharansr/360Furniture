"""End-to-end automated QA suite for Furniture360 ERPNext customisations, Telegram bot, and Portal APIs."""

import io
import json
import time
import unittest
from datetime import date
from unittest.mock import patch

import frappe
from frappe.model.workflow import WorkflowPermissionError, apply_workflow
from frappe.utils import add_days, flt, nowdate, today
from werkzeug.datastructures import FileStorage
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request as WerkzeugRequest

from furniture360.api import (
	ai_order,
	commerce_diagnostics,
	commerce_setup,
	dispatch_evidence as de_api,
	portal_accounts,
	portal_admin,
	portal_auth,
	portal_orders,
	portal_products,
	telegram as daily_telegram,
)
from furniture360.api import erp_queries as erp
from furniture360.api.commerce_schema import Request as AIRequest
from furniture360.api.telegram_bot import order as tg_order
from furniture360.furniture360.doctype.dispatch_evidence.dispatch_evidence import PACKING_CHECKS
from furniture360.utils import check_backorders


def _minimal_pdf_bytes():
	from pypdf import PdfWriter

	writer = PdfWriter()
	writer.add_blank_page(width=200, height=200)
	buf = io.BytesIO()
	writer.write(buf)
	return buf.getvalue()


class Furniture360LifecycleTestCase(unittest.TestCase):
	def setUp(self):
		frappe.db.rollback()
		frappe.db.savepoint("f360_e2e")
		frappe.set_user("Administrator")
		self.orig_conf = {
			k: frappe.conf.get(k)
			for k in (
				"commerce_user",
				"commerce_company",
				"commerce_public_price_list",
				"commerce_warehouses",
				"commerce_gemini_api_key",
				"commerce_telegram_bot_token",
				"CHAT_ID",
			)
		}
		frappe.conf.commerce_user = commerce_setup.SERVICE_USER
		frappe.conf.commerce_company = "Furniture360"
		frappe.conf.commerce_public_price_list = "Standard Retail Selling"
		frappe.conf.commerce_warehouses = ["Finished Goods - F360", "Stores - F360"]
		frappe.conf.commerce_gemini_api_key = "test-gemini-key"
		frappe.conf.commerce_telegram_bot_token = "test-bot-token"
		frappe.conf.CHAT_ID = "2109202132"
		frappe.cache().delete_key("f360:daily_report_sent:Furniture360:" + str(nowdate()))

	def tearDown(self):
		frappe.set_user("Administrator")
		for k, v in self.orig_conf.items():
			if v is None:
				frappe.conf.pop(k, None)
			else:
				frappe.conf[k] = v
		frappe.db.rollback(save_point="f360_e2e")
		frappe.db.rollback()

	def _make_user(self, email, user_type="System User", roles=None, enabled=1):
		u = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": email.split("@")[0],
				"enabled": enabled,
				"user_type": user_type,
				"send_welcome_email": 0,
				"new_password": "TeakWood#Chennai!2026",
			}
		)
		for r in roles or []:
			u.append("roles", {"role": r})
		u.insert(ignore_permissions=True)
		return u.name

	def _make_customer_account(self, email, name, group, price_list, role, portal_type, tg_id=None):
		u = self._make_user(email, user_type="Website User", roles=[role], enabled=1)
		c = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": name,
				"customer_type": "Company" if portal_type == "Dealer" else "Individual",
				"customer_group": group,
				"default_price_list": price_list,
				"custom_portal_type": portal_type,
				"custom_portal_status": "Approved",
				"custom_preferred_language": "en",
				"custom_telegram_user_id": tg_id,
			}
		)
		c.append("portal_users", {"user": u})
		c.insert(ignore_permissions=True)
		addr = frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": name,
				"address_type": "Shipping",
				"address_line1": "10 Anna Salai",
				"city": "Chennai",
				"state": "Tamil Nadu",
				"pincode": "600002",
				"country": "India",
				"links": [{"link_doctype": "Customer", "link_name": c.name}],
			}
		)
		addr.insert(ignore_permissions=True)
		return u, c.name, addr.name

	def test_01_master_data_and_diagnostics(self):
		self.assertEqual(frappe.db.get_value("Company", "Furniture360", "default_currency"), "INR")
		self.assertTrue(frappe.db.exists("Price List", {"name": "Standard Retail Selling", "selling": 1}))
		self.assertTrue(frappe.db.exists("Price List", {"name": "Wholesale Selling", "selling": 1}))
		self.assertGreater(frappe.db.count("Item", {"is_sales_item": 1, "disabled": 0}), 0)
		self.assertGreater(frappe.db.count("Supplier"), 0)
		commerce_diagnostics.readiness()

	def test_02_procurement_backorder_dispatch_invoice_and_daily_report(self):
		stock_user = self._make_user("qa_stock_user@example.com", roles=["Stock User", "Stock Manager", "Sales User", "Accounts User"])
		# Also create a Stock-User-only account to verify packing approval role restriction
		warehouse_clerk = self._make_user("qa_clerk@example.com", roles=["Stock User"])
		_, cust_name, _ = self._make_customer_account(
			"qa_buyer@example.com", "QA Retail Buyer", "Retail Customer", "Standard Retail Selling", "Customer", "Retail"
		)

		supplier = frappe.db.get_value("Supplier", {}, "name")
		warehouse = "Finished Goods - F360"
		item_code = frappe.db.get_value(
			"Item",
			{"is_sales_item": 1, "is_stock_item": 1, "disabled": 0, "has_variants": 0},
			"name",
		)
		self.assertIsNotNone(supplier)
		self.assertIsNotNone(item_code)

		# 1. Submitted Sales Order requiring item stock
		so = frappe.get_doc(
			{
				"doctype": "Sales Order",
				"company": "Furniture360",
				"customer": cust_name,
				"transaction_date": today(),
				"delivery_date": add_days(today(), 4),
				"selling_price_list": "Standard Retail Selling",
				"items": [
					{
						"item_code": item_code,
						"qty": 2,
						"rate": 5000,
						"warehouse": warehouse,
						"delivery_date": add_days(today(), 4),
					}
				],
			}
		).insert(ignore_permissions=True)
		so.submit()

		# 2. Procurement: Supplier PO -> Purchase Receipt adds positive stock & triggers Backorder Alert
		po = frappe.get_doc(
			{
				"doctype": "Purchase Order",
				"company": "Furniture360",
				"supplier": supplier,
				"transaction_date": today(),
				"schedule_date": today(),
				"items": [
					{
						"item_code": item_code,
						"qty": 3,
						"rate": 3200,
						"warehouse": warehouse,
						"schedule_date": today(),
					}
				],
			}
		).insert(ignore_permissions=True)
		po.submit()

		pr = frappe.get_doc(
			{
				"doctype": "Purchase Receipt",
				"company": "Furniture360",
				"supplier": supplier,
				"posting_date": today(),
				"items": [
					{
						"item_code": item_code,
						"qty": 3,
						"rate": 3200,
						"warehouse": warehouse,
						"purchase_order": po.name,
						"purchase_order_item": po.items[0].name,
					}
				],
			}
		).insert(ignore_permissions=True)
		pr.submit()

		published = []
		with patch("furniture360.utils.send_alert.frappe.publish_realtime", side_effect=lambda *a, **kw: published.append((a, kw))):
			check_backorders.check_backorders("Purchase Receipt", pr.name, force=True)
			# Duplicate invocation on same voucher without force must be deduplicated
			check_backorders.check_backorders("Purchase Receipt", pr.name, force=False)

		self.assertGreater(len(published), 0)
		recipients = {kw.get("user") for _, kw in published}
		self.assertIn(stock_user, recipients)
		self.assertNotIn("qa_buyer@example.com", recipients)
		payload = published[0][1]["message"]
		self.assertEqual(payload["item_code"], item_code)
		self.assertEqual(flt(payload["received_qty"]), 3.0)
		self.assertTrue(any(o["sales_order"] == so.name and o["delivery_date"] for o in payload["orders"]))

		# 3. Draft Delivery Note blocked from submission without approved Dispatch Evidence
		dn = frappe.get_doc(
			{
				"doctype": "Delivery Note",
				"company": "Furniture360",
				"customer": cust_name,
				"posting_date": today(),
				"items": [
					{
						"item_code": item_code,
						"qty": 1,
						"rate": 5000,
						"warehouse": warehouse,
						"against_sales_order": so.name,
						"so_detail": so.items[0].name,
					}
				],
			}
		).insert(ignore_permissions=True)

		with self.assertRaises(frappe.ValidationError) as ctx:
			dn.submit()
		self.assertIn(
			"Please create and approve Dispatch Evidence before submitting this Delivery Note.",
			str(ctx.exception),
		)

		# Create Dispatch Evidence via whitelisted Delivery Note button API -> auto-populates 5 checks in Pending
		frappe.set_user(warehouse_clerk)
		self.assertIsNone(de_api.get_dispatch_evidence_for_dn(dn.name))
		with patch.object(frappe.db, "commit"):
			ev_name = de_api.create_dispatch_evidence(dn.name)
			# Duplicate call returns existing record without creating a second Dispatch Evidence
			self.assertEqual(de_api.create_dispatch_evidence(dn.name), ev_name)
		self.assertEqual(de_api.get_dispatch_evidence_for_dn(dn.name), ev_name)

		ev = frappe.get_doc("Dispatch Evidence", ev_name)
		self.assertEqual(ev.customer, cust_name)
		self.assertEqual(ev.company, "Furniture360")
		self.assertEqual([r.check_description for r in ev.packing_checklist], list(PACKING_CHECKS))
		self.assertTrue(all(r.outcome == "Pending" for r in ev.packing_checklist))

		# Server prevents adding, deleting, or altering checklist descriptions
		ev.packing_checklist[0].check_description = "Tampered description"
		with self.assertRaises(frappe.ValidationError):
			ev.save()
		ev.reload()
		ev.append("packing_checklist", {"check_description": "Extra check", "outcome": "Yes"})
		with self.assertRaises(frappe.ValidationError):
			ev.save()

		# Warehouse Stock User can update Outcome/Remarks before approval, but cannot approve packing
		ev.reload()
		for r in ev.packing_checklist:
			r.outcome = "Yes"
			r.remarks = "Checked"
		ev.save()
		ev.packing_approved = 1
		ev.released_by = "Administrator"  # Attempt spoof
		with self.assertRaises(frappe.PermissionError):
			ev.save()

		# Stock Manager cannot approve when any item is Not Applicable or Pending
		frappe.set_user(stock_user)
		ev.reload()
		ev.packing_checklist[0].outcome = "Not Applicable"
		ev.packing_approved = 1
		with self.assertRaises(frappe.ValidationError):
			ev.save()

		# Approve cleanly with all 5 checks = Yes; server sets released_by/released_at
		ev.reload()
		for r in ev.packing_checklist:
			r.outcome = "Yes"
		ev.packing_approved = 1
		ev.released_by = "Administrator"
		ev.save()
		ev.reload()
		self.assertEqual(ev.released_by, stock_user)
		self.assertIsNotNone(ev.released_at)

		# Approved checklist cannot be altered while approved
		ev.packing_checklist[0].remarks = "Edited after approval"
		with self.assertRaises(frappe.PermissionError):
			ev.save()

		# Editing DN item qty invalidates packing approval automatically
		dn.reload()
		dn.items[0].qty = 2
		dn.save(ignore_permissions=True)
		ev.reload()
		self.assertEqual(ev.packing_approved, 0)
		self.assertIsNone(ev.released_by)
		with self.assertRaises(frappe.ValidationError):
			dn.submit()

		# Re-approve & submit DN
		for r in ev.packing_checklist:
			r.outcome = "Yes"
		ev.packing_approved = 1
		ev.save()
		dn.reload()
		dn.submit()
		self.assertEqual(dn.docstatus, 1)

		# Return Delivery Note bypasses Dispatch Evidence requirement
		ret_dn = frappe.get_doc(
			{
				"doctype": "Delivery Note",
				"company": "Furniture360",
				"customer": cust_name,
				"is_return": 1,
				"return_against": dn.name,
				"posting_date": today(),
				"items": [
					{
						"item_code": item_code,
						"qty": -1,
						"rate": 5000,
						"warehouse": warehouse,
						"dn_detail": dn.items[0].name,
					}
				],
			}
		).insert(ignore_permissions=True)
		ret_dn.submit()
		self.assertEqual(ret_dn.docstatus, 1)

		# Cannot tamper with or delete submitted DN's Dispatch Evidence
		ev.reload()
		ev.packing_checklist[0].remarks = "Tamper"
		with self.assertRaises(frappe.PermissionError):
			ev.save()
		with self.assertRaises(frappe.PermissionError):
			ev.delete()
		frappe.set_user("Administrator")
		with self.assertRaises(frappe.ValidationError):
			ev.delete()

		# 4. Sales Invoice + Return + Daily Sales Overview Telegram Report
		frappe.set_user("Administrator")
		si = frappe.get_doc(
			{
				"doctype": "Sales Invoice",
				"company": "Furniture360",
				"customer": cust_name,
				"posting_date": today(),
				"due_date": add_days(today(), 7),
				"items": [
					{
						"item_code": item_code,
						"qty": 2,
						"rate": 5000,
						"sales_order": so.name,
						"so_detail": so.items[0].name,
						"delivery_note": dn.name,
						"dn_detail": dn.items[0].name,
					}
				],
			}
		).insert(ignore_permissions=True)
		si.submit()

		summary = daily_telegram.build_daily_sales_summary(report_date=today(), company="Furniture360")
		self.assertGreaterEqual(summary["sales_orders"]["count"], 1)
		self.assertGreaterEqual(summary["sales_invoices"]["count"], 1)
		msg = daily_telegram.format_daily_sales_message(summary)
		self.assertIn("FURNITURE360 — DAILY SALES OVERVIEW", msg)
		self.assertIn("₹", msg)

		with patch("furniture360.api.telegram.requests.post") as mock_post:
			mock_post.return_value.ok = True
			mock_post.return_value.content = b'{"ok": true}'
			mock_post.return_value.json.return_value = {"ok": True}
			res1 = daily_telegram.todays(report_date=today())
			res2 = daily_telegram.todays(report_date=today())
			self.assertTrue(res1["ok"])
			self.assertEqual(res2.get("skipped"), "already_sent")
			self.assertEqual(mock_post.call_count, 1)

	def test_03_registration_workflow_and_portal_isolation(self):
		sm_user = self._make_user("qa_sm@example.com", roles=["Sales Manager"])
		su_user = self._make_user("qa_su@example.com", roles=["Sales User"])

		frappe.set_user("Guest")
		with patch.object(frappe.db, "commit"):
			r_cust = portal_auth.register_customer(
				full_name="QA Retail Customer",
				email="qa_retail_reg@example.com",
				password="TeakWood#Chennai!2026",
				mobile_no="9876543210",
				address_line1="12 Anna Salai",
				city="Chennai",
				state="Tamil Nadu",
				pincode="600002",
			)
			r_dealer = portal_auth.request_dealer_account(
				company_name="QA Timber Co",
				contact_name="Arun",
				email="qa_dealer_reg@example.com",
				password="TeakWood#Chennai!2026",
				mobile_no="9876543212",
				gstin="33AAACA1234F1Z2",
			)

		self.assertEqual(r_cust["portal_status"], "Pending Approval")
		self.assertEqual(r_dealer["portal_status"], "Pending Approval")
		self.assertEqual(frappe.db.get_value("User", "qa_dealer_reg@example.com", "enabled"), 0)

		# Sales User cannot approve
		frappe.set_user(su_user)
		with self.assertRaises((frappe.PermissionError, WorkflowPermissionError)):
			apply_workflow(frappe.get_doc("Portal Registration", r_cust["registration"]), "Approve")

		# Sales Manager cannot reject without reason
		frappe.set_user(sm_user)
		d_doc = frappe.get_doc("Portal Registration", r_dealer["registration"])
		with self.assertRaises(frappe.ValidationError):
			apply_workflow(d_doc, "Reject")

		# Sales Manager approves both
		apply_workflow(frappe.get_doc("Portal Registration", r_cust["registration"]), "Approve")
		apply_workflow(frappe.get_doc("Portal Registration", r_dealer["registration"]), "Approve")

		# Role pricing & admin endpoint isolation
		frappe.set_user("qa_retail_reg@example.com")
		self.assertEqual(portal_auth.me()["role"], "customer")
		with self.assertRaises(frappe.PermissionError):
			portal_admin.admin_dashboard()
		with self.assertRaises(frappe.PermissionError):
			portal_orders.extract_dealer_po()

		frappe.set_user("qa_dealer_reg@example.com")
		self.assertEqual(portal_auth.me()["role"], "dealer")
		self.assertEqual(portal_products.portal_product("F360-DC-001")["product"]["rate"], 5800.0)

	def test_04_web_telegram_unified_orders_and_performance(self):
		u1, c1, addr1 = self._make_customer_account(
			"qa_web1@example.com",
			"QA Web One",
			"Wholesale Dealer",
			"Wholesale Selling",
			commerce_setup.DEALER_ROLE_NAME,
			"Dealer",
			tg_id="777888999",
		)
		u2, _, _ = self._make_customer_account(
			"qa_web2@example.com", "QA Web Two", "Retail Customer", "Standard Retail Selling", "Customer", "Retail"
		)

		# Web cart -> checkout -> idempotent draft Sales Order
		frappe.set_user(u1)
		with patch.object(frappe.db, "commit"):
			cart = portal_orders.add_to_cart("F360-DC-001", 2)
			self.assertEqual(cart["subtotal"], 11600.0)
			summary = portal_orders.preview_checkout(
				delivery_date=add_days(today(), 5),
				shipping_address_name=addr1,
				po_reference="QA-PO-2026-1",
			)
			res1 = portal_orders.confirm_checkout(summary["confirmation_token"])
			res2 = portal_orders.confirm_checkout(summary["confirmation_token"])
			self.assertEqual(res1["sales_order"], res2["sales_order"])
			self.assertTrue(res2.get("duplicate_prevented"))
			self.assertEqual(frappe.db.get_value("Sales Order", res1["sales_order"], "docstatus"), 0)

			# Sync language on profile -> reflected for Telegram fallback
			portal_accounts.update_profile(preferred_language="tanglish")
			self.assertEqual(
				frappe.db.get_value("Customer", c1, "custom_preferred_language"),
				"tanglish",
			)

		# Cross-customer order access blocked
		frappe.set_user(u2)
		with self.assertRaises(frappe.PermissionError):
			portal_orders.get_order(res1["sales_order"])

		# Invalid PDF upload rejected
		frappe.set_user(u1)
		bad_file = FileStorage(stream=io.BytesIO(b"not a pdf"), filename="bad.pdf", content_type="application/pdf")
		builder = EnvironBuilder(
			path="/api/method/furniture360.api.portal_orders.extract_dealer_po",
			method="POST",
			base_url="http://furniture360.localhost",
			data={"file": bad_file},
		)
		frappe.local.request = WerkzeugRequest(builder.get_environ())
		try:
			with self.assertRaises(ValueError):
				portal_orders.extract_dealer_po()
		finally:
			frappe.local.request = None

		# Telegram language inherits Customer's "tanglish" & button nav responds quickly
		frappe.set_user("Administrator")
		commerce_setup.commerce_config if hasattr(commerce_setup, "commerce_config") else None
		prev_user = frappe.session.user
		try:
			frappe.set_user(commerce_setup.SERVICE_USER)
			self.assertEqual(erp.verified_customer("777888999"), c1)
			t0 = time.perf_counter()
			ev_obj = frappe._dict(
				name="UPD-QA-1",
				payload=json.dumps(
					{
						"update_id": 90001,
						"message": {
							"from": {"id": 777888999},
							"chat": {"id": 777888999, "type": "private"},
							"text": "/start",
						},
					}
				),
			)
			res = tg_order.handle(ev_obj)
			elapsed_ms = (time.perf_counter() - t0) * 1000
			self.assertLess(elapsed_ms, 1000)
			self.assertIn("Vanakkam", res["text"])
		finally:
			frappe.set_user(prev_user)

		# Performance check on batched admin endpoints
		frappe.set_user("Administrator")
		t0 = time.perf_counter()
		dash = portal_admin.admin_dashboard()
		prods = portal_admin.list_products(page=1, page_size=20)
		ai_act = portal_admin.ai_activity(page=1, page_size=20)
		admin_ms = (time.perf_counter() - t0) * 1000
		self.assertIn("pending_registrations", dash["metrics"])
		self.assertLess(admin_ms, 1500)
		self.assertLessEqual(len(prods["items"]), 20)
		self.assertLessEqual(len(ai_act["activities"]), 20)


def run():
	try:
		suite = unittest.defaultTestLoader.loadTestsFromTestCase(Furniture360LifecycleTestCase)
		result = unittest.TextTestRunner(verbosity=2).run(suite)
		if not result.wasSuccessful():
			raise RuntimeError(
				f"Lifecycle tests failed: {len(result.failures)} failures, {len(result.errors)} errors"
			)
		print(f"All {result.testsRun} lifecycle tests passed.")
	finally:
		frappe.db.rollback()

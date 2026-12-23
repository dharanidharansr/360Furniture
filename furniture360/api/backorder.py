"""Document hooks for real-time backorder availability checks."""

import frappe
from frappe.utils import cint

from furniture360.api import commerce_config


def on_stock_submit(doc, method=None):
	"""Enqueue a post-commit backorder check for positive stock movements in Furniture360."""
	if doc.docstatus != 1 or doc.company != commerce_config.company():
		return
	if doc.doctype in ("Delivery Note", "Sales Invoice") and not cint(doc.get("is_return")):
		return
	if doc.doctype == "Purchase Invoice" and not cint(doc.get("update_stock")):
		return

	frappe.enqueue(
		"furniture360.utils.check_backorders.check_backorders",
		voucher_type=doc.doctype,
		voucher_no=doc.name,
		enqueue_after_commit=True,
	)

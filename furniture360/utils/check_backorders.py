"""Background worker logic to detect newly stocked items with pending Sales Orders."""

from collections import defaultdict

import frappe
from frappe.utils import flt, now_datetime

from furniture360.api import commerce_config
from furniture360.utils.get_pending_orders import get_pending_orders
from furniture360.utils.send_alert import send_alert


def check_backorders(voucher_type, voucher_no, force=False):
	"""Evaluate positive stock movements on a submitted voucher and emit unique backorder alerts."""
	if not frappe.db.exists(voucher_type, voucher_no):
		return
	doc = frappe.get_doc(voucher_type, voucher_no)
	if doc.docstatus != 1 or doc.company != commerce_config.company():
		return

	dedup_key = f"f360:bo:{voucher_type}:{voucher_no}"
	cache = frappe.cache()
	if not force and cache.get_value(dedup_key):
		return

	entries = frappe.get_all(
		"Stock Ledger Entry",
		filters={"voucher_type": voucher_type, "voucher_no": voucher_no, "is_cancelled": 0},
		fields=["item_code", "warehouse", "actual_qty"],
		limit_page_length=1000,
	)
	movements = defaultdict(float)
	for entry in entries:
		if flt(entry.actual_qty) > 0:
			movements[(entry.item_code, entry.warehouse)] += flt(entry.actual_qty)

	if not movements:
		return

	item_codes = sorted({code for code, _ in movements})
	items_map = {
		r.name: r
		for r in frappe.get_all(
			"Item",
			filters={"name": ["in", item_codes]},
			fields=["name", "item_name", "stock_uom"],
			limit_page_length=len(item_codes),
		)
	}

	alerts_sent = 0
	for (item_code, warehouse), received_qty in movements.items():
		if received_qty <= 0:
			continue
		stock = frappe.db.get_value(
			"Bin",
			{"item_code": item_code, "warehouse": warehouse},
			["actual_qty", "reserved_qty", "reserved_stock"],
			as_dict=True,
		)
		if not stock or flt(stock.actual_qty) <= 0:
			continue

		orders = get_pending_orders(item_code, doc.company, warehouse)
		if not orders:
			continue

		item_info = items_map.get(item_code) or {}
		actual_qty = flt(stock.actual_qty)
		reserved = max(flt(stock.reserved_stock), flt(stock.reserved_qty))
		free_qty = max(actual_qty - reserved, 0.0)
		serialized_orders = [
			{
				"sales_order": o.sales_order,
				"customer": o.customer,
				"customer_name": o.customer_name or o.customer,
				"delivery_date": str(o.delivery_date or ""),
				"pending_qty": flt(o.pending_qty, 3),
			}
			for o in orders
		]
		send_alert(
			{
				"alert_id": f"{voucher_type}:{voucher_no}:{item_code}:{warehouse}",
				"voucher_type": voucher_type,
				"voucher_no": voucher_no,
				"item_code": item_code,
				"item_name": item_info.get("item_name") or item_code,
				"warehouse": warehouse,
				"stock_uom": item_info.get("stock_uom") or "Nos",
				"received_qty": flt(received_qty, 3),
				"actual_qty": flt(actual_qty, 3),
				"free_qty": flt(free_qty, 3),
				"pending_qty": flt(sum(flt(o.pending_qty) for o in orders), 3),
				"pending_orders": len({o.sales_order for o in orders}),
				"orders": serialized_orders,
				"created_at": str(now_datetime()),
			}
		)
		alerts_sent += 1

	if alerts_sent or movements:
		cache.set_value(dedup_key, 1, expires_in_sec=300)

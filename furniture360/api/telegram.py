"""Scheduled Daily Sales Overview reported via Telegram."""

import frappe
import requests
from frappe.utils import cint, flt, formatdate, getdate, nowdate

from furniture360.api import commerce_config
from furniture360.api.telegram_bot.messages import format_inr


def build_daily_sales_summary(report_date=None, company=None):
	"""Gather verified Sales Order, Sales Invoice, and operational metrics for a date."""
	comp = company or commerce_config.company()
	target_date = str(getdate(report_date) if report_date else getdate(nowdate()))

	so = frappe.db.sql(
		"""
		SELECT
			COUNT(name) AS cnt,
			COALESCE(SUM(COALESCE(rounded_total, grand_total)), 0) AS total
		FROM `tabSales Order`
		WHERE docstatus = 1
		  AND company = %(company)s
		  AND transaction_date = %(date)s
		  AND status != 'Closed'
		""",
		{"company": comp, "date": target_date},
		as_dict=True,
	)[0]

	si_regular = frappe.db.sql(
		"""
		SELECT
			COUNT(name) AS cnt,
			COALESCE(SUM(COALESCE(rounded_total, grand_total)), 0) AS total
		FROM `tabSales Invoice`
		WHERE docstatus = 1
		  AND company = %(company)s
		  AND posting_date = %(date)s
		  AND is_return = 0
		""",
		{"company": comp, "date": target_date},
		as_dict=True,
	)[0]

	si_returns = frappe.db.sql(
		"""
		SELECT
			COUNT(name) AS cnt,
			COALESCE(SUM(COALESCE(rounded_total, grand_total)), 0) AS total
		FROM `tabSales Invoice`
		WHERE docstatus = 1
		  AND company = %(company)s
		  AND posting_date = %(date)s
		  AND is_return = 1
		""",
		{"company": comp, "date": target_date},
		as_dict=True,
	)[0]

	pending_deliveries = frappe.db.count(
		"Sales Order",
		{
			"company": comp,
			"docstatus": 1,
			"per_delivered": ["<", 100],
			"status": ["not in", ["Closed", "Completed", "Cancelled", "On Hold"]],
		},
	)
	awaiting_review = frappe.db.count("Sales Order", {"company": comp, "docstatus": 0})
	backorder_lines = frappe.db.sql(
		"""
		SELECT COUNT(*)
		FROM `tabSales Order` so
		INNER JOIN `tabSales Order Item` soi ON soi.parent = so.name
		LEFT JOIN `tabBin` b ON b.item_code = soi.item_code AND b.warehouse = soi.warehouse
		WHERE so.docstatus = 1
		  AND so.company = %(company)s
		  AND so.status NOT IN ('Closed', 'Completed', 'Cancelled', 'On Hold')
		  AND soi.delivered_by_supplier = 0
		  AND soi.qty > soi.delivered_qty
		  AND ((soi.qty - soi.delivered_qty) * COALESCE(NULLIF(soi.conversion_factor, 0), 1))
		      > GREATEST(COALESCE(b.actual_qty, 0) - GREATEST(COALESCE(b.reserved_stock, 0), COALESCE(b.reserved_qty, 0)), 0)
		""",
		{"company": comp},
	)[0][0]

	net_invoiced = flt(si_regular.total) + flt(si_returns.total)
	return {
		"company": comp,
		"report_date": target_date,
		"sales_orders": {"count": cint(so.cnt), "total": flt(so.total, 2)},
		"sales_invoices": {
			"count": cint(si_regular.cnt),
			"returns_count": cint(si_returns.cnt),
			"gross_total": flt(si_regular.total, 2),
			"returns_total": flt(si_returns.total, 2),
			"net_total": flt(net_invoiced, 2),
		},
		"operations": {
			"pending_deliveries": cint(pending_deliveries),
			"awaiting_review": cint(awaiting_review),
			"backorder_lines": cint(backorder_lines),
		},
	}


def format_daily_sales_message(summary):
	"""Format verified daily sales overview in Furniture360 HTML for Telegram."""
	date_label = formatdate(summary["report_date"], "dd MMM yyyy")
	so = summary["sales_orders"]
	si = summary["sales_invoices"]
	ops = summary["operations"]
	invoice_line = f"- Number of Invoices: {si['count']}"
	if si["returns_count"]:
		invoice_line += f" ({si['returns_count']} credit note(s))"
	return "\n".join(
		[
			"<b>FURNITURE360 — DAILY SALES OVERVIEW</b>",
			f"Reporting Date: {date_label}",
			"",
			"<b>Sales Orders</b>",
			f"- Number of Orders: {so['count']}",
			f"- Total Order Value: {format_inr(so['total'])}",
			"",
			"<b>Sales Invoices</b>",
			invoice_line,
			f"- Net Invoiced Value: {format_inr(si['net_total'])}",
			"",
			"<b>Operational Summary</b>",
			f"- Pending Deliveries: {ops['pending_deliveries']}",
			f"- Orders Awaiting Review: {ops['awaiting_review']}",
			f"- Backorder Item Lines Short on Stock: {ops['backorder_lines']}",
		]
	)


def todays(report_date=None, force=False):
	"""Send today's Daily Sales Overview to the configured Telegram reporting chat."""
	comp = commerce_config.company()
	target_date = str(getdate(report_date) if report_date else getdate(nowdate()))
	cache_key = f"f360:daily_report_sent:{comp}:{target_date}"
	cache = frappe.cache()
	if not force and cache.get_value(cache_key):
		return {"ok": True, "skipped": "already_sent", "report_date": target_date}

	bot_token = commerce_config.setting("telegram_bot_token") or frappe.conf.get("BOT_ID")
	chat_id = commerce_config.setting("report_chat_id") or frappe.conf.get("CHAT_ID")
	if not bot_token or not chat_id:
		frappe.log_error(
			title="Daily Sales Overview Configuration Missing",
			message="Missing Telegram bot token or reporting CHAT_ID in site configuration.",
		)
		return {"ok": False, "error": "missing_config"}

	summary = build_daily_sales_summary(report_date=target_date, company=comp)
	msg = format_daily_sales_message(summary)

	try:
		resp = requests.post(
			f"https://api.telegram.org/bot{bot_token}/sendMessage",
			data={"chat_id": str(chat_id), "text": msg, "parse_mode": "HTML"},
			timeout=(10, 20),
		)
		payload = resp.json() if resp.content else {}
		if not resp.ok or not payload.get("ok"):
			frappe.log_error(
				title="Daily Sales Overview Telegram Failure",
				message=f"Telegram API error ({resp.status_code}): {payload.get('description', 'Unknown error')}",
			)
			return {"ok": False, "error": "telegram_api_error"}
	except requests.RequestException, ValueError:
		frappe.log_error(
			title="Daily Sales Overview Network Failure",
			message="Failed to deliver Daily Sales Overview over Telegram HTTPS API.",
		)
		return {"ok": False, "error": "network_error"}

	cache.set_value(cache_key, 1, expires_in_sec=86400)
	return {"ok": True, "report_date": target_date, "summary": summary}

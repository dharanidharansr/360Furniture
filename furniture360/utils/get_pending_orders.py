"""Query pending Sales Orders waiting on a specific item and warehouse."""

import frappe


def get_pending_orders(item_code, company, warehouse):
	"""Return submitted open Sales Order lines with pending quantities in Stock UOM."""
	return frappe.db.sql(
		"""
		SELECT
			so.name AS sales_order,
			so.customer,
			so.customer_name,
			COALESCE(soi.delivery_date, so.delivery_date) AS delivery_date,
			soi.item_code,
			soi.qty AS ordered_qty,
			soi.delivered_qty,
			soi.uom,
			(soi.qty - soi.delivered_qty) * COALESCE(NULLIF(soi.conversion_factor, 0), 1) AS pending_qty
		FROM `tabSales Order` so
		INNER JOIN `tabSales Order Item` soi ON so.name = soi.parent
		WHERE so.docstatus = 1
		  AND so.company = %(company)s
		  AND soi.item_code = %(item_code)s
		  AND soi.warehouse = %(warehouse)s
		  AND soi.qty > soi.delivered_qty
		  AND soi.delivered_by_supplier = 0
		  AND so.status NOT IN ('Closed', 'Completed', 'Cancelled', 'On Hold')
		ORDER BY COALESCE(soi.delivery_date, so.delivery_date) ASC, so.transaction_date ASC, so.creation ASC, soi.idx ASC
		""",
		{"item_code": item_code, "company": company, "warehouse": warehouse},
		as_dict=True,
	)

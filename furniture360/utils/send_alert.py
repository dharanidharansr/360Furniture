"""Real-time backorder Socket.IO publisher scoped to authorised Furniture360 staff."""

import frappe

from furniture360.api import commerce_setup

ALERT_ROLES = ("Sales Manager", "Sales User", "Stock Manager", "Stock User", "System Manager")


def send_alert(data):
	"""Emit a real-time backorder alert only to active authorised System Users."""
	users = frappe.db.sql(
		"""
		SELECT DISTINCT u.name
		FROM `tabUser` u
		INNER JOIN `tabHas Role` hr ON hr.parent = u.name AND hr.parenttype = 'User'
		WHERE u.enabled = 1
		  AND u.user_type = 'System User'
		  AND u.name NOT IN ('Guest', %(service_user)s)
		  AND hr.role IN %(roles)s
		""",
		{"service_user": commerce_setup.SERVICE_USER, "roles": ALERT_ROLES},
		pluck=True,
	)
	if "Administrator" not in users and frappe.db.get_value("User", "Administrator", "enabled"):
		users.append("Administrator")

	for user_id in sorted(set(users)):
		frappe.publish_realtime(
			"f360_backorder_alert",
			message=data,
			user=user_id,
			after_commit=True,
		)

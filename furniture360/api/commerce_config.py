import os

import frappe


def setting(key, default=None):
	return os.environ.get("F360_" + key.upper()) or frappe.conf.get("commerce_" + key, default)


def required(key):
	value = setting(key)
	if not value:
		raise RuntimeError("Missing commerce configuration: " + key)
	return value


def integration_user():
	user = required("user")
	if user in ("Administrator", "Guest") or not frappe.db.get_value("User", user, "enabled"):
		raise RuntimeError("An enabled dedicated integration user is required")
	roles = frappe.get_roles(user)
	allowed = {"Furniture360 Commerce", "All", "Guest", "Desk User"}
	if "Furniture360 Commerce" not in roles or set(roles) - allowed:
		raise RuntimeError("Use only the dedicated Furniture360 Commerce role")
	frappe.set_user(user)


def company():
	return setting("company", "Furniture360")

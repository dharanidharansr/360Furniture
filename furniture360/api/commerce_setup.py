"""Idempotent custom fields, roles, permissions, Workflow, Workspace shortcuts, and backfill."""

import json
import secrets

import frappe

ROLE_NAME = "Furniture360 Commerce"
DEALER_ROLE_NAME = "Furniture360 Dealer"
SERVICE_USER = "furniture360-commerce@example.com"
WORKFLOW_NAME = "Portal Registration Approval"

CUSTOM_FIELDS = [
	{
		"dt": "Customer",
		"fieldname": "custom_telegram_user_id",
		"label": "Telegram User ID",
		"fieldtype": "Data",
		"insert_after": "customer_name",
		"unique": 1,
		"no_copy": 1,
		"permlevel": 1,
	},
	{
		"dt": "Customer",
		"fieldname": "custom_portal_type",
		"label": "Portal Account Type",
		"fieldtype": "Select",
		"options": "\nRetail\nDealer",
		"insert_after": "customer_group",
		"no_copy": 1,
	},
	{
		"dt": "Customer",
		"fieldname": "custom_portal_status",
		"label": "Portal Status",
		"fieldtype": "Select",
		"options": "\nPending Approval\nApproved\nRejected\nSuspended",
		"insert_after": "custom_portal_type",
		"no_copy": 1,
	},
	{
		"dt": "Customer",
		"fieldname": "custom_preferred_language",
		"label": "Preferred Language",
		"fieldtype": "Select",
		"options": "en\nta\ntanglish",
		"default": "en",
		"insert_after": "custom_portal_status",
	},
	{
		"dt": "Item",
		"fieldname": "custom_website_published",
		"label": "Published on Website",
		"fieldtype": "Check",
		"default": "0",
		"insert_after": "is_sales_item",
	},
	{
		"dt": "Item",
		"fieldname": "custom_website_featured",
		"label": "Featured on Website",
		"fieldtype": "Check",
		"default": "0",
		"insert_after": "custom_website_published",
	},
	{
		"dt": "Item",
		"fieldname": "custom_public_description",
		"label": "Website Public Description",
		"fieldtype": "Small Text",
		"insert_after": "custom_website_featured",
	},
	{
		"dt": "Sales Order",
		"fieldname": "custom_commerce_request",
		"label": "Commerce Request",
		"fieldtype": "Data",
		"insert_after": "po_date",
		"unique": 1,
		"read_only": 1,
		"no_copy": 1,
	},
	{
		"dt": "Sales Order",
		"fieldname": "custom_commerce_po_key",
		"label": "Commerce PO Key",
		"fieldtype": "Data",
		"insert_after": "custom_commerce_request",
		"unique": 1,
		"read_only": 1,
		"no_copy": 1,
		"hidden": 1,
	},
	{
		"dt": "Sales Order",
		"fieldname": "custom_commerce_channel",
		"label": "Commerce Channel",
		"fieldtype": "Select",
		"options": "\nCustomer Portal\nDealer Portal\nTelegram\nERPNext",
		"insert_after": "custom_commerce_po_key",
		"read_only": 1,
		"no_copy": 1,
	},
]

ROLE_PERMISSIONS = {
	"Customer": {"read": 1},
	"Customer Credit Limit": {"read": 1},
	"Customer Group": {"read": 1},
	"Territory": {"read": 1},
	"Item": {"read": 1},
	"Item Group": {"read": 1},
	"Item Price": {"read": 1},
	"Price List": {"read": 1},
	"Pricing Rule": {"read": 1},
	"Company": {"read": 1},
	"Warehouse": {"read": 1},
	"Bin": {"read": 1},
	"UOM": {"read": 1},
	"Address": {"read": 1},
	"Contact": {"read": 1},
	"Currency": {"read": 1},
	"Account": {"read": 1},
	"Cost Center": {"read": 1},
	"Tax Category": {"read": 1},
	"Sales Taxes and Charges Template": {"read": 1},
	"Item Tax Template": {"read": 1},
	"Payment Terms Template": {"read": 1},
	"Sales Invoice": {"read": 1, "print": 1},
	"Delivery Note": {"read": 1},
	"Dispatch Evidence": {"read": 1},
	"Stock Reservation Entry": {"read": 1},
	"Sales Partner": {"read": 1},
	"Sales Order": {"read": 1, "create": 1, "write": 1},
	"Issue": {"read": 1, "create": 1, "write": 1},
	"File": {"read": 1, "create": 1, "write": 1},
	"Journal Entry": {"read": 1},
	"Payment Entry": {"read": 1},
}


def validate_customer(doc, method=None):
	"""Validate optional Telegram User ID on Customer save."""
	raw = doc.get("custom_telegram_user_id")
	if raw is None or raw == "":
		doc.custom_telegram_user_id = None
		return
	cleaned = str(raw).strip()
	if not cleaned.isdigit() or int(cleaned) <= 0:
		frappe.throw("Telegram User ID must be a positive numeric Telegram ID.")
	doc.custom_telegram_user_id = cleaned


def _ensure_role(role_name, desk_access=0):
	if not frappe.db.exists("Role", role_name):
		frappe.get_doc({"doctype": "Role", "role_name": role_name, "desk_access": desk_access}).insert(
			ignore_permissions=True
		)


def _ensure_custom_field(spec):
	name = f"{spec['dt']}-{spec['fieldname']}"
	if frappe.db.exists("Custom Field", name):
		return False
	doc = frappe.new_doc("Custom Field")
	doc.update(spec)
	doc.insert(ignore_permissions=True)
	return True


def _ensure_permission(doctype, role, perms, permlevel=0):
	from frappe.permissions import add_permission, update_permission_property

	if not frappe.db.exists("DocType", doctype):
		return
	existing = frappe.db.get_value(
		"Custom DocPerm", {"parent": doctype, "role": role, "permlevel": permlevel}, "name"
	)
	if not existing:
		add_permission(doctype, role, permlevel)
	for prop, value in perms.items():
		update_permission_property(doctype, role, permlevel, prop, value, validate=False)


def _ensure_workflow():
	if not frappe.db.exists("DocType", "Portal Registration"):
		return
	for state_name, style in (
		("Pending Approval", "Warning"),
		("Approved", "Success"),
		("Rejected", "Danger"),
	):
		if not frappe.db.exists("Workflow State", state_name):
			frappe.get_doc(
				{"doctype": "Workflow State", "workflow_state_name": state_name, "style": style}
			).insert(ignore_permissions=True)
	for action_name in ("Approve", "Reject"):
		if not frappe.db.exists("Workflow Action Master", action_name):
			frappe.get_doc(
				{"doctype": "Workflow Action Master", "workflow_action_name": action_name}
			).insert(ignore_permissions=True)

	if frappe.db.exists("Workflow", WORKFLOW_NAME):
		return

	wf = frappe.get_doc(
		{
			"doctype": "Workflow",
			"workflow_name": WORKFLOW_NAME,
			"document_type": "Portal Registration",
			"is_active": 1,
			"override_status": 0,
			"send_email_alert": 0,
			"workflow_state_field": "workflow_state",
		}
	)
	wf.append(
		"states",
		{
			"state": "Pending Approval",
			"doc_status": "0",
			"update_field": "approval_status",
			"update_value": "Pending Approval",
			"allow_edit": "All",
		},
	)
	wf.append(
		"states",
		{
			"state": "Approved",
			"doc_status": "0",
			"update_field": "approval_status",
			"update_value": "Approved",
			"allow_edit": "System Manager",
		},
	)
	wf.append(
		"states",
		{
			"state": "Rejected",
			"doc_status": "0",
			"update_field": "approval_status",
			"update_value": "Rejected",
			"allow_edit": "System Manager",
		},
	)
	for role in ("Sales Manager", "System Manager"):
		wf.append(
			"transitions",
			{
				"state": "Pending Approval",
				"action": "Approve",
				"next_state": "Approved",
				"allowed": role,
				"allow_self_approval": 0,
			},
		)
		wf.append(
			"transitions",
			{
				"state": "Pending Approval",
				"action": "Reject",
				"next_state": "Rejected",
				"allowed": role,
				"allow_self_approval": 0,
			},
		)
	wf.insert(ignore_permissions=True)


def _ensure_selling_workspace_shortcut():
	if not frappe.db.exists("Workspace", "Selling"):
		return
	ws = frappe.get_doc("Workspace", "Selling")
	if any(s.link_to == "Portal Registration" for s in ws.shortcuts):
		return
	ws.append(
		"shortcuts",
		{
			"label": "Portal Registrations",
			"link_to": "Portal Registration",
			"type": "DocType",
			"doc_view": "List",
			"color": "Green",
		},
	)
	try:
		content = json.loads(ws.content or "[]")
		if not any(b.get("data", {}).get("shortcut_name") == "Portal Registrations" for b in content):
			content.insert(
				0,
				{"id": "f360_portal_reg", "type": "shortcut", "data": {"shortcut_name": "Portal Registrations", "col": 4}},
			)
			ws.content = json.dumps(content)
	except Exception:
		pass
	ws.save(ignore_permissions=True)


def _backfill_portal_registrations():
	"""Create Portal Registration records for existing portal Customers (e.g., pending dealers)."""
	if not frappe.db.exists("DocType", "Portal Registration"):
		return
	customers = frappe.get_all(
		"Customer",
		filters={"custom_portal_status": ["in", ["Pending Approval", "Approved", "Rejected"]]},
		fields=[
			"name",
			"customer_name",
			"customer_group",
			"default_price_list",
			"mobile_no",
			"email_id",
			"custom_portal_type",
			"custom_portal_status",
		],
	)
	for c in customers:
		user_name = frappe.db.get_value("Portal User", {"parenttype": "Customer", "parent": c.name}, "user")
		email = (c.email_id or user_name or "").strip().lower()
		if not email:
			continue
		if frappe.db.exists("Portal Registration", {"email": email}) or frappe.db.exists(
			"Portal Registration", {"customer": c.name}
		):
			continue
		user_full = frappe.db.get_value("User", user_name, "full_name") if user_name else None
		account_type = (
			c.custom_portal_type
			if c.custom_portal_type in ("Retail", "Dealer")
			else ("Dealer" if c.customer_group in ("Wholesale Dealer", "Corporate Institutional") else "Retail")
		)
		status = c.custom_portal_status or "Pending Approval"

		# Ensure unapproved/rejected accounts cannot log in or hold Dealer role before approval
		if status in ("Pending Approval", "Rejected") and user_name and frappe.db.exists("User", user_name):
			u = frappe.get_doc("User", user_name)
			if u.user_type == "Website User":
				changed = False
				if u.enabled:
					u.enabled = 0
					changed = True
				if any(r.role == DEALER_ROLE_NAME for r in u.roles):
					u.roles = [r for r in u.roles if r.role != DEALER_ROLE_NAME]
					changed = True
				if changed:
					u.save(ignore_permissions=True)

		addr_name = frappe.db.get_value(
			"Dynamic Link",
			{"link_doctype": "Customer", "link_name": c.name, "parenttype": "Address"},
			"parent",
		)
		addr = (
			frappe.db.get_value("Address", addr_name, ["address_line1", "city", "state", "pincode"], as_dict=True)
			if addr_name
			else {}
		) or {}

		reg = frappe.get_doc(
			{
				"doctype": "Portal Registration",
				"account_type": account_type,
				"full_name": user_full or c.customer_name,
				"company_name": c.customer_name if account_type == "Dealer" else "",
				"email": email,
				"mobile_no": c.mobile_no or "0000000000",
				"address_line1": addr.get("address_line1") or "",
				"city": addr.get("city") or "",
				"state": addr.get("state") or "",
				"pincode": addr.get("pincode") or "",
				"user": user_name,
				"customer": c.name,
				"assigned_customer_group": c.customer_group,
				"assigned_price_list": c.default_price_list
				or ("Wholesale Selling" if account_type == "Dealer" else "Standard Retail Selling"),
				"approval_status": "Pending Approval",
				"workflow_state": "Pending Approval",
				"rejection_reason": "Backfilled rejected record" if status == "Rejected" else "",
			}
		)
		reg.flags.skip_provisioning = True
		reg.insert(ignore_permissions=True)
		if status in ("Approved", "Rejected"):
			frappe.db.set_value(
				"Portal Registration",
				reg.name,
				{"approval_status": status, "workflow_state": status},
				update_modified=False,
			)


def _initial_website_catalogue_sync():
	"""One-time initialization when website fields are first installed."""
	public_pl = frappe.conf.get("commerce_public_price_list") or "Standard Retail Selling"
	priced_items = set(
		frappe.get_all(
			"Item Price",
			filters={"price_list": public_pl, "selling": 1},
			pluck="item_code",
			limit_page_length=5000,
		)
	)
	items = frappe.get_all(
		"Item",
		filters={"disabled": 0, "is_sales_item": 1, "has_variants": 0},
		fields=["name", "item_group"],
		order_by="name asc",
		limit_page_length=5000,
	)
	featured_groups = set()
	for row in items:
		if row.name in priced_items and row.name.startswith("F360-"):
			frappe.db.set_value("Item", row.name, "custom_website_published", 1, update_modified=False)
			if row.item_group not in featured_groups and len(featured_groups) < 6:
				frappe.db.set_value("Item", row.name, "custom_website_featured", 1, update_modified=False)
				featured_groups.add(row.item_group)


def _backfill_commerce_channels():
	frappe.db.sql(
		"""
		UPDATE `tabSales Order`
		SET custom_commerce_channel = 'Telegram'
		WHERE IFNULL(custom_commerce_request, '') != ''
		  AND IFNULL(custom_commerce_channel, '') = ''
		"""
	)


def _backfill_dispatch_evidence_metadata():
	if not frappe.db.exists("DocType", "Dispatch Evidence"):
		return
	if frappe.get_meta("Dispatch Evidence").has_field("company"):
		frappe.db.sql(
			"""
			UPDATE `tabDispatch Evidence` de
			INNER JOIN `tabDelivery Note` dn ON dn.name = de.delivery_note
			SET de.company = dn.company
			WHERE IFNULL(de.company, '') = ''
			"""
		)


def setup():
	"""Install custom fields, roles, permissions, Workflow, and Workspace links."""
	_ensure_role(ROLE_NAME, desk_access=0)
	_ensure_role(DEALER_ROLE_NAME, desk_access=0)
	created_item_publish = False
	created_channel = False
	for spec in CUSTOM_FIELDS:
		created = _ensure_custom_field(spec)
		if created and spec["dt"] == "Item" and spec["fieldname"] == "custom_website_published":
			created_item_publish = True
		if created and spec["dt"] == "Sales Order" and spec["fieldname"] == "custom_commerce_channel":
			created_channel = True
	for doctype, perms in ROLE_PERMISSIONS.items():
		_ensure_permission(doctype, ROLE_NAME, perms, permlevel=0)
	_ensure_permission("Customer", "System Manager", {"read": 1, "write": 1}, permlevel=1)
	_ensure_permission(
		"Dispatch Evidence",
		"Stock Manager",
		{"read": 1, "write": 1, "create": 1, "delete": 0, "print": 1, "report": 1, "email": 1, "export": 1},
	)
	_ensure_permission(
		"Dispatch Evidence",
		"Stock User",
		{"read": 1, "write": 1, "create": 1, "delete": 0, "print": 1, "report": 1},
	)
	_ensure_workflow()
	_ensure_selling_workspace_shortcut()
	_backfill_portal_registrations()
	_backfill_dispatch_evidence_metadata()
	frappe.clear_cache()
	if created_item_publish:
		_initial_website_catalogue_sync()
	if created_channel:
		_backfill_commerce_channels()


def configure_local():
	"""Idempotent local provisioning for the inspected Furniture360 site."""
	from frappe.installer import update_site_config

	setup()
	if not frappe.db.exists("User", SERVICE_USER):
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": SERVICE_USER,
				"first_name": "Furniture360",
				"last_name": "Commerce",
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
				"new_password": secrets.token_urlsafe(24),
			}
		)
		user.append("roles", {"role": ROLE_NAME})
		user.insert(ignore_permissions=True)
	updates = {}
	for key, default in (
		("commerce_user", SERVICE_USER),
		("commerce_company", "Furniture360"),
		("commerce_public_price_list", "Standard Retail Selling"),
		("commerce_warehouses", ["Finished Goods - F360", "Stores - F360"]),
	):
		if not frappe.conf.get(key):
			updates[key] = default
	if updates:
		update_site_config(frappe.local.site, updates)
	frappe.db.commit()

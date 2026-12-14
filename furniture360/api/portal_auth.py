"""Server-side portal authentication, role mapping, registration, and rate limiting."""

import re

import frappe
from frappe.utils import validate_email_address

from furniture360.api import commerce_config, commerce_setup
from furniture360.api import erp_queries as erp

ADMIN_ROLES = {"System Manager", "Sales Manager", "Sales User"}
DEALER_GROUPS = {"Wholesale Dealer", "Corporate Institutional"}


def _rate_limit(bucket, limit=10, window_seconds=300):
	ip = getattr(frappe.local, "request_ip", None) or "local"
	key = f"f360:rl:{bucket}:{ip}"
	cache = frappe.cache()
	count = int(cache.get_value(key) or 0) + 1
	cache.set_value(key, count, expires_in_sec=window_seconds)
	if count > limit:
		frappe.throw("Too many requests. Please wait a few minutes and try again.", frappe.RateLimitExceededError)


def run_as_commerce(fn, *args, **kwargs):
	"""Execute fixed erp_queries under the restricted Commerce service user, restoring caller."""
	caller = frappe.session.user
	try:
		commerce_config.integration_user()
		return fn(*args, **kwargs)
	finally:
		frappe.set_user(caller)


def resolve_portal_context():
	"""Resolve authenticated Frappe user into a strict portal role and linked Customer."""
	user = frappe.session.user
	if not user or user == "Guest":
		return {"role": "guest", "user": "Guest", "customer": None}

	user_doc = frappe.db.get_value(
		"User", user, ["name", "full_name", "enabled", "user_type"], as_dict=True
	)
	if not user_doc or not user_doc.enabled:
		frappe.throw("This account is currently disabled.", frappe.PermissionError)

	roles = set(frappe.get_roles(user))
	if user_doc.user_type == "System User" and (roles & ADMIN_ROLES):
		return {
			"role": "admin",
			"user": user_doc.name,
			"full_name": user_doc.full_name or user_doc.name,
			"roles": sorted(roles),
			"customer": None,
			"portal_status": "Approved",
			"language": "en",
		}

	if frappe.db.exists("DocType", "Portal Registration"):
		reg = frappe.db.get_value(
			"Portal Registration",
			{"user": user},
			["name", "approval_status", "workflow_state", "rejection_reason", "customer"],
			as_dict=True,
		)
		if reg:
			reg_status = reg.workflow_state or reg.approval_status
			if reg_status in ("Pending Approval", "Rejected"):
				return {
					"role": "guest",
					"user": user_doc.name,
					"full_name": user_doc.full_name or user_doc.name,
					"customer": reg.customer,
					"portal_status": reg_status,
					"rejection_reason": reg.rejection_reason or "",
					"language": "en",
				}

	customer_name = frappe.db.get_value(
		"Portal User", {"parenttype": "Customer", "user": user}, "parent"
	)
	if not customer_name:
		return {
			"role": "guest",
			"user": user_doc.name,
			"full_name": user_doc.full_name or user_doc.name,
			"customer": None,
			"portal_status": "Unlinked",
			"language": "en",
		}

	cust = frappe.db.get_value(
		"Customer",
		customer_name,
		[
			"name",
			"customer_name",
			"customer_group",
			"customer_type",
			"disabled",
			"custom_portal_type",
			"custom_portal_status",
			"custom_preferred_language",
		],
		as_dict=True,
	)
	if not cust or cust.disabled:
		frappe.throw("Customer account is disabled.", frappe.PermissionError)

	status = cust.custom_portal_status or "Approved"
	is_dealer = commerce_setup.DEALER_ROLE_NAME in roles or (
		cust.custom_portal_type == "Dealer" or cust.customer_group in DEALER_GROUPS
	)
	role = "dealer" if is_dealer else "customer"
	return {
		"role": role,
		"user": user_doc.name,
		"full_name": user_doc.full_name or cust.customer_name,
		"roles": sorted(roles),
		"customer": cust.name,
		"customer_name": cust.customer_name,
		"customer_group": cust.customer_group,
		"portal_status": status,
		"language": cust.custom_preferred_language or "en",
	}


def require_portal_customer(dealer_only=False, retail_only=False):
	ctx = resolve_portal_context()
	if ctx["role"] not in ("customer", "dealer") or not ctx.get("customer"):
		frappe.throw("Please sign in with an authorised customer or dealer account.", frappe.PermissionError)
	if ctx.get("portal_status") != "Approved":
		frappe.throw(
			f"Your portal account status is '{ctx.get('portal_status')}'. Contact Furniture360 staff.",
			frappe.PermissionError,
		)
	if dealer_only and ctx["role"] != "dealer":
		frappe.throw("Dealer account access is required.", frappe.PermissionError)
	if retail_only and ctx["role"] != "customer":
		frappe.throw("Retail customer access is required.", frappe.PermissionError)
	return ctx


def require_portal_admin():
	ctx = resolve_portal_context()
	if ctx["role"] != "admin":
		frappe.throw("Administrator access is required.", frappe.PermissionError)
	return ctx


@frappe.whitelist(allow_guest=True)
def me():
	return resolve_portal_context()


@frappe.whitelist(allow_guest=True)
def register_customer(
	full_name,
	email,
	password,
	mobile_no,
	address_line1=None,
	city=None,
	state=None,
	pincode=None,
):
	"""Public retail customer self-registration. Never grants dealer or admin roles."""
	_rate_limit("register_customer", limit=10, window_seconds=600)
	full_name = " ".join((full_name or "").split())[:140]
	email = (email or "").strip().lower()
	mobile_no = " ".join((mobile_no or "").split())[:30]
	if len(full_name) < 2:
		frappe.throw("Please enter your full name.")
	validate_email_address(email, throw=True)
	if not password or len(password) < 8:
		frappe.throw("Password must be at least 8 characters.")
	if not re.search(r"\d{7,15}", re.sub(r"\D", "", mobile_no)):
		frappe.throw("Please enter a valid mobile number.")
	if frappe.db.exists("User", email) or frappe.db.exists("Portal Registration", {"email": email}):
		frappe.throw("An account with this email address already exists.")

	pin = str(pincode).strip() if pincode else ""
	if pin and not re.fullmatch(r"\d{6}", pin):
		frappe.throw("Please enter a valid 6-digit pincode.")

	parts = full_name.split(" ", 1)
	first_name = parts[0]
	last_name = parts[1] if len(parts) > 1 else ""

	# Create disabled Website User + Portal Registration awaiting ERPNext Desk approval.
	prev = frappe.session.user
	try:
		frappe.set_user("Administrator")
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": first_name,
				"last_name": last_name,
				"mobile_no": mobile_no,
				"enabled": 0,
				"user_type": "Website User",
				"send_welcome_email": 0,
				"new_password": password,
			}
		)
		user.append("roles", {"role": "Customer"})
		user.insert(ignore_permissions=True)

		retail_pl = commerce_config.setting("public_price_list", "Standard Retail Selling")
		reg = frappe.get_doc(
			{
				"doctype": "Portal Registration",
				"account_type": "Retail",
				"full_name": full_name,
				"email": email,
				"mobile_no": mobile_no,
				"address_line1": (address_line1 or "").strip()[:200] or None,
				"city": (city or "").strip()[:100] or None,
				"state": (state or "").strip()[:100] or None,
				"pincode": pin or None,
				"user": user.name,
				"assigned_customer_group": "Retail Customer",
				"assigned_price_list": retail_pl,
				"approval_status": "Pending Approval",
				"workflow_state": "Pending Approval",
			}
		)
		reg.insert(ignore_permissions=True)

		frappe.db.commit()
		return {
			"ok": True,
			"registration": reg.name,
			"portal_status": "Pending Approval",
			"message": (
				"Your registration request has been submitted and is Pending Approval. "
				"You will be able to sign in once a Furniture360 Sales Manager approves your account."
			),
		}
	finally:
		frappe.set_user(prev)


@frappe.whitelist(allow_guest=True)
def request_dealer_account(
	company_name,
	contact_name,
	email,
	password,
	mobile_no,
	gstin=None,
	address_line1=None,
	city=None,
	state=None,
	pincode=None,
):
	"""Dealer registration request; remains disabled/Pending Approval until ERPNext Desk workflow approval."""
	_rate_limit("request_dealer_account", limit=8, window_seconds=600)
	company_name = " ".join((company_name or "").split())[:140]
	contact_name = " ".join((contact_name or "").split())[:140]
	email = (email or "").strip().lower()
	mobile_no = " ".join((mobile_no or "").split())[:30]
	if len(company_name) < 2 or len(contact_name) < 2:
		frappe.throw("Please enter your business name and contact person.")
	validate_email_address(email, throw=True)
	if not password or len(password) < 8:
		frappe.throw("Password must be at least 8 characters.")
	if not re.search(r"\d{7,15}", re.sub(r"\D", "", mobile_no)):
		frappe.throw("Please enter a valid business phone number.")
	if frappe.db.exists("User", email) or frappe.db.exists("Portal Registration", {"email": email}):
		frappe.throw("An account with this email address already exists.")

	pin = str(pincode).strip() if pincode else ""
	if pin and not re.fullmatch(r"\d{6}", pin):
		frappe.throw("Please enter a valid 6-digit pincode.")

	parts = contact_name.split(" ", 1)
	prev = frappe.session.user
	try:
		frappe.set_user("Administrator")
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": parts[0],
				"last_name": parts[1] if len(parts) > 1 else "",
				"mobile_no": mobile_no,
				"enabled": 0,  # Disabled until approved via ERPNext Desk Workflow.
				"user_type": "Website User",
				"send_welcome_email": 0,
				"new_password": password,
			}
		)
		# Grant only baseline Customer role until Desk approval elevates to Wholesale Dealer.
		user.append("roles", {"role": "Customer"})
		user.insert(ignore_permissions=True)

		reg = frappe.get_doc(
			{
				"doctype": "Portal Registration",
				"account_type": "Dealer",
				"full_name": contact_name,
				"company_name": company_name,
				"email": email,
				"mobile_no": mobile_no,
				"gstin": (gstin or "").strip()[:40] or None,
				"address_line1": (address_line1 or "").strip()[:200] or None,
				"city": (city or "").strip()[:100] or None,
				"state": (state or "").strip()[:100] or None,
				"pincode": pin or None,
				"user": user.name,
				"assigned_customer_group": "Wholesale Dealer",
				"assigned_price_list": "Wholesale Selling",
				"approval_status": "Pending Approval",
				"workflow_state": "Pending Approval",
			}
		)
		reg.insert(ignore_permissions=True)

		frappe.db.commit()
		return {
			"ok": True,
			"registration": reg.name,
			"portal_status": "Pending Approval",
			"message": (
				"Your wholesale dealer registration request has been submitted and is Pending Approval. "
				"Our team will verify your business details in ERPNext before enabling portal access."
			),
		}
	finally:
		frappe.set_user(prev)


@frappe.whitelist(allow_guest=True)
def registration_status(email):
	"""Return Pending Approval or Rejected status (and rejection reason) for disabled portal accounts."""
	_rate_limit("registration_status", limit=20, window_seconds=300)
	email = (email or "").strip().lower()
	if not email or "@" not in email:
		return {"portal_status": "Unknown"}

	if frappe.db.exists("DocType", "Portal Registration"):
		reg = frappe.db.get_value(
			"Portal Registration",
			{"email": email},
			["approval_status", "workflow_state", "rejection_reason", "account_type"],
			as_dict=True,
		)
		if reg:
			st = reg.workflow_state or reg.approval_status
			if st in ("Pending Approval", "Rejected"):
				return {
					"portal_status": st,
					"account_type": reg.account_type,
					"rejection_reason": reg.rejection_reason or "",
				}

	cust_status = frappe.db.get_value("Customer", {"email_id": email}, "custom_portal_status")
	if cust_status in ("Pending Approval", "Rejected", "Suspended"):
		return {"portal_status": cust_status, "rejection_reason": ""}
	return {"portal_status": "Unknown"}


@frappe.whitelist(allow_guest=True)
def forgot_password(email):
	_rate_limit("forgot_password", limit=6, window_seconds=600)
	email = (email or "").strip().lower()
	validate_email_address(email, throw=True)
	if frappe.db.exists("User", {"name": email, "enabled": 1}):
		try:
			from frappe.core.doctype.user.user import reset_password

			reset_password(email)
		except Exception:
			# Do not leak mail transport internals or user existence.
			pass
	return {
		"ok": True,
		"message": "If an active account exists for this email address, password reset instructions have been sent.",
	}


@frappe.whitelist(allow_guest=True)
def reset_password(key, new_password):
	_rate_limit("reset_password", limit=8, window_seconds=600)
	if not key or not new_password or len(new_password) < 8:
		frappe.throw("Valid reset key and a password of at least 8 characters are required.")
	from frappe.core.doctype.user.user import update_password

	res = update_password(new_password=new_password, key=key)
	if not res:
		frappe.throw("The password reset link is invalid or expired.")
	return {"ok": True, "message": "Password updated successfully. You may now sign in."}

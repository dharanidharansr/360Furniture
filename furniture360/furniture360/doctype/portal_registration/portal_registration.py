"""Server-side controller for Portal Registration approval and rejection."""

import re

import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime

from furniture360.api import commerce_config, commerce_setup

APPROVER_ROLES = {"Sales Manager", "System Manager"}


class PortalRegistration(Document):
	def validate(self):
		if self.email:
			self.email = self.email.strip().lower()

		if not self.assigned_customer_group:
			self.assigned_customer_group = (
				"Wholesale Dealer" if self.account_type == "Dealer" else "Retail Customer"
			)
		if not self.assigned_price_list:
			self.assigned_price_list = (
				"Wholesale Selling"
				if self.account_type == "Dealer"
				else commerce_config.setting("public_price_list", "Standard Retail Selling")
			)

		# Sync approval_status with workflow_state
		target_state = self.workflow_state or self.approval_status or "Pending Approval"
		self.approval_status = target_state
		self.workflow_state = target_state

		prev = self.get_doc_before_save()
		prev_state = prev.workflow_state if prev else "Pending Approval"

		if prev and prev_state != target_state:
			self._verify_approver()

		if target_state == "Rejected" and not (self.rejection_reason or "").strip():
			frappe.throw("Please enter a Rejection Reason before rejecting this registration.")

		if target_state == "Approved" and prev_state != "Approved":
			self._verify_approver()
			self.approved_by = frappe.session.user
			self.approved_on = now_datetime()

		if target_state == "Rejected" and prev_state != "Rejected":
			self._verify_approver()
			self.rejected_by = frappe.session.user
			self.rejected_on = now_datetime()

	def on_update(self):
		if getattr(self.flags, "skip_provisioning", False):
			return
		prev = self.get_doc_before_save()
		prev_state = prev.workflow_state if prev else None
		target_state = self.workflow_state or self.approval_status
		if target_state == "Approved" and prev_state != "Approved":
			self._provision_approved_account()
		elif target_state == "Rejected" and prev_state != "Rejected":
			self._deactivate_rejected_account()

	def _verify_approver(self):
		user = frappe.session.user
		if user == "Guest":
			frappe.throw("Authentication is required.", frappe.PermissionError)
		if user != "Administrator":
			roles = set(frappe.get_roles(user))
			if not (roles & APPROVER_ROLES):
				frappe.throw(
					"Only Sales Manager or System Manager can approve or reject registrations.",
					frappe.PermissionError,
				)
			if self.user and self.user == user:
				frappe.throw("Users cannot approve or reject their own registration.", frappe.PermissionError)

	def _resolve_user(self):
		user_name = self.user or frappe.db.get_value("User", {"email": self.email}, "name") or (
			self.email if frappe.db.exists("User", self.email) else None
		)
		if not user_name:
			frappe.throw(f"Registered User for '{self.email}' could not be found.")
		return frappe.get_doc("User", user_name)

	def _provision_approved_account(self):
		self._verify_approver()
		caller = frappe.session.user
		try:
			frappe.set_user("Administrator")
			user_doc = self._resolve_user()
			if user_doc.user_type != "Website User":
				frappe.throw("Only Website User accounts can be provisioned through Portal Registration.")

			is_dealer = self.account_type == "Dealer"
			target_role = commerce_setup.DEALER_ROLE_NAME if is_dealer else "Customer"
			cust_group = self.assigned_customer_group or (
				"Wholesale Dealer" if is_dealer else "Retail Customer"
			)
			price_list = self.assigned_price_list or (
				"Wholesale Selling"
				if is_dealer
				else commerce_config.setting("public_price_list", "Standard Retail Selling")
			)

			# Enable user & assign exact portal role without granting privileged roles
			user_doc.enabled = 1
			existing_roles = {r.role for r in user_doc.roles}
			if not is_dealer:
				user_doc.roles = [r for r in user_doc.roles if r.role != commerce_setup.DEALER_ROLE_NAME]
				if "Customer" not in existing_roles:
					user_doc.append("roles", {"role": "Customer"})
			else:
				if target_role not in existing_roles:
					user_doc.append("roles", {"role": target_role})
			user_doc.save(ignore_permissions=True)

			# Link or create Customer without duplicating
			cust_name = (
				self.customer
				or frappe.db.get_value("Portal User", {"parenttype": "Customer", "user": user_doc.name}, "parent")
				or frappe.db.get_value("Customer", {"email_id": self.email}, "name")
			)
			if cust_name and frappe.db.exists("Customer", cust_name):
				cust_doc = frappe.get_doc("Customer", cust_name)
			else:
				display_name = (self.company_name or self.full_name) if is_dealer else self.full_name
				cust_doc = frappe.get_doc(
					{
						"doctype": "Customer",
						"customer_name": display_name,
						"customer_type": "Company" if is_dealer else "Individual",
						"mobile_no": self.mobile_no,
						"email_id": self.email,
						"custom_preferred_language": "en",
					}
				)
				if is_dealer and self.gstin and frappe.get_meta("Customer").has_field("tax_id"):
					cust_doc.tax_id = self.gstin

			cust_doc.customer_group = cust_group
			cust_doc.default_price_list = price_list
			cust_doc.custom_portal_type = self.account_type
			cust_doc.custom_portal_status = "Approved"
			cust_doc.disabled = 0
			if not any(r.user == user_doc.name for r in cust_doc.get("portal_users") or []):
				cust_doc.append("portal_users", {"user": user_doc.name})
			cust_doc.save(ignore_permissions=True)

			# Create Address if supplied and Customer has no linked Address yet
			if (
				self.address_line1
				and self.city
				and self.state
				and self.pincode
				and re.fullmatch(r"\d{6}", str(self.pincode).strip())
			):
				has_addr = frappe.db.exists(
					"Dynamic Link",
					{"link_doctype": "Customer", "link_name": cust_doc.name, "parenttype": "Address"},
				)
				if not has_addr:
					addr = frappe.get_doc(
						{
							"doctype": "Address",
							"address_title": cust_doc.customer_name,
							"address_type": "Billing" if is_dealer else "Shipping",
							"address_line1": self.address_line1,
							"city": self.city,
							"state": self.state,
							"pincode": str(self.pincode).strip(),
							"country": "India",
							"phone": self.mobile_no,
							"is_shipping_address": 1,
							"is_primary_address": 1,
						}
					)
					addr.append("links", {"link_doctype": "Customer", "link_name": cust_doc.name})
					addr.insert(ignore_permissions=True)

			frappe.db.set_value(
				"Portal Registration",
				self.name,
				{
					"user": user_doc.name,
					"customer": cust_doc.name,
					"approval_status": "Approved",
				},
				update_modified=False,
			)
			self.user = user_doc.name
			self.customer = cust_doc.name
		finally:
			frappe.set_user(caller)

	def _deactivate_rejected_account(self):
		self._verify_approver()
		caller = frappe.session.user
		try:
			frappe.set_user("Administrator")
			user_name = self.user or frappe.db.get_value("User", {"email": self.email}, "name")
			if user_name and frappe.db.exists("User", user_name):
				u = frappe.get_doc("User", user_name)
				if u.user_type == "Website User":
					changed = False
					if u.enabled:
						u.enabled = 0
						changed = True
					if any(r.role == commerce_setup.DEALER_ROLE_NAME for r in u.roles):
						u.roles = [r for r in u.roles if r.role != commerce_setup.DEALER_ROLE_NAME]
						changed = True
					if changed:
						u.save(ignore_permissions=True)

			cust_name = self.customer or frappe.db.get_value(
				"Portal User", {"parenttype": "Customer", "user": user_name}, "parent"
			)
			if cust_name and frappe.db.exists("Customer", cust_name):
				cust_doc = frappe.get_doc("Customer", cust_name)
				cust_doc.custom_portal_status = "Rejected"
				cust_doc.disabled = 1
				cust_doc.save(ignore_permissions=True)
		finally:
			frappe.set_user(caller)

"""Server-side controller for Pre-Delivery Packing Checklist and approval."""

import hashlib
import json

import frappe
from frappe.model.document import Document
from frappe.utils import cint, flt, now_datetime

PACKING_CHECKS = (
	"Correct item and quantity.",
	"No scratches or damages.",
	"All fittings and accessories included.",
	"Protective wrapping verified.",
	"Ready for transportation.",
)
APPROVER_ROLES = {"Stock Manager", "System Manager"}


def compute_dn_snapshot(dn_doc):
	"""Build canonical digest of customer and line items to detect material Delivery Note edits."""
	payload = {
		"company": dn_doc.company,
		"customer": dn_doc.customer,
		"is_return": cint(dn_doc.is_return),
		"items": [
			{
				"item_code": r.item_code,
				"qty": flt(r.qty, 4),
				"uom": r.uom,
				"warehouse": r.warehouse,
			}
			for r in (dn_doc.items or [])
		],
	}
	encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
	return hashlib.sha256(encoded).hexdigest()


class DispatchEvidence(Document):
	def before_validate(self):
		"""Reset server-controlled release audit fields before link validation runs."""
		prev = self.get_doc_before_save()
		if cint(self.packing_approved):
			if prev and cint(prev.packing_approved):
				self.released_by = prev.released_by
				self.released_at = prev.released_at
			else:
				self.released_by = frappe.session.user
				self.released_at = now_datetime()
		else:
			self.released_by = None
			self.released_at = None

	def validate(self):
		if not self.delivery_note:
			frappe.throw("Please select a Delivery Note.")

		dn = frappe.get_doc("Delivery Note", self.delivery_note)
		if dn.docstatus == 2:
			frappe.throw("Cannot maintain Dispatch Evidence for a cancelled Delivery Note.")
		if cint(dn.is_return):
			frappe.throw("Packing checklist is not applicable to Sales Return Delivery Notes.")

		self.customer = dn.customer
		self.company = dn.company
		current_sig = compute_dn_snapshot(dn)
		prev = self.get_doc_before_save()

		# Do not allow silent changes after the Delivery Note has been submitted.
		if (
			prev
			and dn.docstatus == 1
			and not getattr(self.flags, "allow_submitted_dn_sync", False)
		):
			frappe.throw(
				"Cannot modify Dispatch Evidence after the linked Delivery Note has been submitted.",
				frappe.PermissionError,
			)

		# Populate mandatory checklist checks on initial creation (or if empty before approval).
		if not self.packing_checklist:
			for check_label in PACKING_CHECKS:
				self.append(
					"packing_checklist",
					{
						"check_description": check_label,
						"outcome": "Pending",
						"remarks": "",
					},
				)
		else:
			descriptions = [row.check_description for row in self.packing_checklist]
			if tuple(descriptions) != PACKING_CHECKS:
				frappe.throw(
					"Packing Checklist rows must match the 5 standard Furniture360 checks without additions, deletions, or description edits."
				)

		if cint(self.packing_approved):
			prev_approved = cint(prev.packing_approved) if prev else 0
			user = frappe.session.user
			if not prev_approved:
				if dn.docstatus != 0:
					frappe.throw("Packing approval can only be granted while the linked Delivery Note is in Draft status.")
				if user != "Administrator" and not (set(frappe.get_roles(user)) & APPROVER_ROLES):
					frappe.throw(
						"Only Stock Manager or System Manager can approve pre-delivery packing.",
						frappe.PermissionError,
					)
				incomplete = [
					row.check_description
					for row in self.packing_checklist
					if row.outcome != "Yes"
				]
				if incomplete:
					frappe.throw(
						"All five packing checklist outcomes must be 'Yes' before approving packing."
					)
				self.released_by = user
				self.released_at = now_datetime()
			else:
				# Prevent modifying approved checklist items while Packing Approved remains enabled.
				if prev and prev.packing_checklist:
					prev_rows = [(r.check_description, r.outcome, r.remarks or "") for r in prev.packing_checklist]
					curr_rows = [(r.check_description, r.outcome, r.remarks or "") for r in self.packing_checklist]
					if prev_rows != curr_rows:
						frappe.throw(
							"Approved packing checklist items cannot be modified unless packing approval is first cleared by an authorised manager.",
							frappe.PermissionError,
						)
				incomplete = [
					row.check_description
					for row in self.packing_checklist
					if row.outcome != "Yes"
				]
				if incomplete:
					frappe.throw(
						"Cannot keep packing approved unless all five checklist outcomes are 'Yes'."
					)
				self.released_by = prev.released_by or user
				self.released_at = prev.released_at or now_datetime()
			self.dn_snapshot = current_sig
		else:
			if prev and cint(prev.packing_approved):
				user = frappe.session.user
				if (
					not getattr(self.flags, "system_invalidation", False)
					and user != "Administrator"
					and not (set(frappe.get_roles(user)) & APPROVER_ROLES)
				):
					frappe.throw(
						"Only Stock Manager or System Manager can revoke packing approval.",
						frappe.PermissionError,
					)
			self.released_by = None
			self.released_at = None
			self.dn_snapshot = current_sig

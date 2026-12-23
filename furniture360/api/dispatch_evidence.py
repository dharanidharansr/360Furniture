"""Delivery Note and Dispatch Evidence lifecycle APIs and validation hooks."""

import frappe
from frappe.utils import cint

from furniture360.api import commerce_config
from furniture360.furniture360.doctype.dispatch_evidence.dispatch_evidence import (
	PACKING_CHECKS,
	compute_dn_snapshot,
)


@frappe.whitelist()
def get_dispatch_evidence_for_dn(delivery_note):
	"""Return existing Dispatch Evidence name for a Delivery Note after permission checks."""
	if not delivery_note or not frappe.db.exists("Delivery Note", delivery_note):
		return None
	frappe.has_permission("Delivery Note", "read", delivery_note, throw=True)
	frappe.has_permission("Dispatch Evidence", "read", throw=True)
	return frappe.db.get_value("Dispatch Evidence", {"delivery_note": delivery_note}, "name")


@frappe.whitelist()
def create_dispatch_evidence(delivery_note):
	"""Create and persist Dispatch Evidence (with 5-row checklist) for a saved draft Furniture360 Delivery Note."""
	if not delivery_note:
		frappe.throw("Please save the Delivery Note first.")
	dn = frappe.get_doc("Delivery Note", delivery_note)
	dn.check_permission("read")
	frappe.has_permission("Dispatch Evidence", "create", throw=True)

	if dn.company != commerce_config.company():
		frappe.throw(f"Dispatch Evidence is only applicable to {commerce_config.company()} Delivery Notes.")
	if dn.docstatus != 0:
		frappe.throw("Dispatch Evidence can only be created for Draft Delivery Notes.")
	if cint(dn.is_return):
		frappe.throw("Dispatch Evidence is not applicable to Sales Return Delivery Notes.")

	existing = frappe.db.get_value("Dispatch Evidence", {"delivery_note": dn.name}, "name")
	if existing:
		return existing

	ev = frappe.get_doc({"doctype": "Dispatch Evidence", "delivery_note": dn.name})
	ev.insert()
	frappe.db.commit()
	return ev.name


def on_delivery_note_validate(doc, method=None):
	"""Invalidate prior packing approval when material Delivery Note fields change."""
	if doc.company != commerce_config.company() or doc.docstatus != 0 or cint(doc.is_return):
		return
	if doc.is_new() or not frappe.db.exists("Dispatch Evidence", {"delivery_note": doc.name}):
		return

	ev_name = frappe.db.get_value("Dispatch Evidence", {"delivery_note": doc.name}, "name")
	ev = frappe.get_doc("Dispatch Evidence", ev_name)
	current_sig = compute_dn_snapshot(doc)
	if cint(ev.packing_approved) and ev.dn_snapshot and ev.dn_snapshot != current_sig:
		ev.packing_approved = 0
		ev.released_by = None
		ev.released_at = None
		ev.dn_snapshot = current_sig
		ev.flags.system_invalidation = True
		ev.save(ignore_permissions=True)
		frappe.msgprint(
			f"Delivery Note details changed. Packing approval on Dispatch Evidence {ev.name} has been reset and requires re-approval.",
			indicator="orange",
		)


def validate_dispatch(doc, method=None):
	"""Require valid Dispatch Evidence packing approval before Delivery Note submission."""
	if doc.company != commerce_config.company() or cint(doc.is_return):
		return

	ev_name = frappe.db.get_value("Dispatch Evidence", {"delivery_note": doc.name}, "name")
	if not ev_name:
		frappe.throw("Please create and approve Dispatch Evidence before submitting this Delivery Note.")

	ev = frappe.get_doc("Dispatch Evidence", ev_name)
	if not cint(ev.packing_approved):
		frappe.throw("Please create and approve Dispatch Evidence before submitting this Delivery Note.")

	if ev.dn_snapshot and ev.dn_snapshot != compute_dn_snapshot(doc):
		frappe.throw(
			"Please create and approve Dispatch Evidence before submitting this Delivery Note. "
			"Delivery Note items or quantities changed after packing approval."
		)

	if not ev.packing_checklist or len(ev.packing_checklist) != len(PACKING_CHECKS) or any(
		row.outcome != "Yes" for row in ev.packing_checklist
	):
		frappe.throw("Please create and approve Dispatch Evidence before submitting this Delivery Note.")


def prevent_deletion(doc, method=None):
	"""Block deletion of approved Dispatch Evidence or evidence tied to a submitted Delivery Note."""
	if cint(doc.packing_approved):
		frappe.throw("Cannot delete approved packing evidence.")
	if doc.delivery_note and frappe.db.get_value("Delivery Note", doc.delivery_note, "docstatus") == 1:
		frappe.throw("Cannot delete Dispatch Evidence linked to a submitted Delivery Note.")

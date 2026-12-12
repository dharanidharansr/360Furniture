import frappe
from frappe.utils import now_datetime
def validate_dispatch(doc, method=None):
    if doc.company!="Furniture360" or doc.is_return:
        return
    approved=frappe.db.get_value(
        "Dispatch Evidence",
        {"delivery_note": doc.name},
        "packing_approved"
    )
    if not approved:
        frappe.throw("Packing approval is required.")

def prevent_deletion(doc, method=None):
    if doc.packing_approved:
        frappe.throw("Cannot delete approved packing evidence.")
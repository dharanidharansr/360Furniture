import frappe
from frappe.utils import flt,now_datetime
def on_stock_submit(doc,methood=None):
    frappe.enqueue("furniture360.utils.check_backorders.check_backorders",
                   voucher_type=doc.doctype,voucher_no=doc.name,enqueue_after_commit=True)
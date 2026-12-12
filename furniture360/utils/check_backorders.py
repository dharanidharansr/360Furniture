import frappe
from collections import defaultdict
from frappe.utils import flt,now_datetime
from furniture360.utils.get_pending_orders import get_pending_orders
from furniture360.utils.send_alert import send_alert
def check_backorders(voucher_type,voucher_no):
    doc=frappe.get_doc(voucher_type,voucher_no)
    if doc.docstatus!=1:
        return
    entries=frappe.get_all("Stock Ledger Entry",
                           filters=dict(voucher_type=voucher_type,voucher_no=voucher_no,is_cancelled=0),
                           fields=["item_code","warehouse","actual_qty"]
    )
    movements=defaultdict(float)
    for e in entries:
        movements[e.item_code,e.warehouse]+=flt(e.actual_qty)

    for (item_code,warehouse),recived_qty in movements.items():
        if recived_qty<=0:
            continue

        stock=frappe.db.get_value("Bin",dict(item_code=item_code,warehouse=warehouse),
                                  ["actual_qty","reserved_stock"],as_dict=True)
        if not stock or flt(stock.actual_qty)<=0:
            continue

        orders=get_pending_orders(item_code,doc.company,warehouse)
        if not orders:
            continue
        item=frappe.get_doc("Item",item_code)
        send_alert({"item_name":item.item_name,"warehouse":warehouse,
                    "stock_uom":item.stock_uom,"recived_qty":recived_qty,
                    "actual_qty":flt(stock.actual_qty),
                    "free_qty":max(flt(stock.actual_qty)-flt(stock.reserved_stock),0),
                    "pending_qty":sum(o.pending_qty for o in orders),
                    "pending_orders":len({o.sales_order for o in orders}),
                    "orders":orders,
                    "created_at":str(now_datetime())
                    })
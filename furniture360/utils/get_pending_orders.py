import frappe

def get_pending_orders(item_code,company,warehouse):
    return frappe.db.sql("""select so.name as sales_order,
    so.customer_name,
    soi.qty as ordered_qty,
    soi.delivered_qty,
    soi.uom,
    (soi.qty-soi.delivered_qty)*soi.conversion_factor as pending_qty
    from `tabSales Order` so 
    join `tabSales Order Item` soi 
    on 
    so.name=soi.parent
    where so.docstatus=1 
    and so.company=%(company)s 
    and soi.item_code=%(item_code)s
    and soi.warehouse=%(warehouse)s 
    and soi.qty>soi.delivered_qty
    and soi.delivered_by_supplier=0 
    and so.status not in ('Closed','Completed','Cancelled','On Hold')
    order by so.transaction_date,so.creation,soi.idx""",{
        "item_code":item_code,
        "company":company,
        "warehouse":warehouse
    },as_dict=True)
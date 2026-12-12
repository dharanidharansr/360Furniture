import frappe
from frappe.integrations.utils import make_post_request
def todays():
    BOT_ID=frappe.conf.get("BOT_ID")
    CHAT_ID=frappe.conf.get("CHAT_ID")
    today=frappe.utils.today()
    si=frappe.db.sql("""select count(name) as cnt,coalesce(sum(grand_total),0)
    as total from `tabSales Invoice` where docstatus=1 and posting_date=%s
    """,today,as_dict=True)[0]
    so=frappe.db.sql("""select count(name) as cnt,sum(grand_total)
    as total from `tabSales Order` where docstatus=1 and transaction_date=%s
    """,today,as_dict=True)[0]
    msg=(f"Sales Summary - {today}\n"
         f"Total Sales Invoice - {si.cnt}\n"
         f"Total Sales Order - {so.cnt}\n"
         f"Total Sales Invoice Amount - {si.total}\n"
         f"Total Sales Order Amount - {so.total}\n")
    make_post_request(f"https://api.telegram.org/bot{BOT_ID}/sendMessage",data={"chat_id":CHAT_ID,"text":msg})
    print("Done")
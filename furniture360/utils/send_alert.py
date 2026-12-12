import frappe

def send_alert(data):
    frappe.publish_realtime("f360_backorder_alert",
                            message=data,
                            user="Administrator",
                            after_commit=True)
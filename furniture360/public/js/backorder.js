function show_backorder_alert(data){
    const esc=frappe.utils.escape_html;
    const deatils={
        "Warehouse":data.warehouse,
        "Stock UOM":data.stock_uom,
        "Received Quantity":data.recived_qty,
        "Available Stock":data.actual_qty,
        "Free Stock":data.free_qty,
        "Pending Sales Orders":data.pending_orders,
        "Total Pending Quantity":data.pending_qty
    };
    let r="";
    for (const lable in deatils){
        r+=`
            <tr>
                <th>${lable}</th>
                <td>${esc(String(deatils[lable]))}</td>
            </tr>
        `;
    }
    let orders="";
    for (const order of data.orders || []){
        orders+=`
            <tr>
                <td>
                    <a href="/app/sales-order/${encodeURIComponent(order.sales_order)}">
                        ${esc(order.sales_order)}
                    </a>
                </td>
                <td>${esc(order.customer_name)}</td>
                <td>${Number(order.pending_qty)}</td>
            </tr>
        `;
    }
    const dialog=new frappe.ui.Dialog({
        title:"Backorder Stock Available",
        size:"large",
        fields:[
            {
                fieldname:"deatils",
                fieldtype:"HTML"
            }
        ],
        primary_action_label:"OK",
        primary_action(){
            dialog.hide();
        }
    });
    dialog.fields_dict.deatils.$wrapper.html(`
        <h4>${esc(data.item_name)}</h4>
        <table class="table table-bordered">
            ${r}
        </table>
        <h5>Pending Sales Order Deatils</h5>
        <table class="table table-bordered">
            <tr>
                <th>Sales Order</th>
                <th>Customer</th>
                <th>Pending Qty</th>
            </tr>
            ${orders}
        </table>
        <small class="text-muted">
            Recived at: ${esc(String(data.created_at).split(".")[0])}
        </small>
        `);
        dialog.show();
}
let a=0;
const ti=setInterval(()=>{
    if(frappe.realtime?.socket){
        clearInterval(ti);
        frappe.realtime.on(
            "f360_backorder_alert",
            show_backorder_alert
        );
    }else if(++a>=60){
        clearInterval(ti);
    }
},500);
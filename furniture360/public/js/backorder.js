(() => {
	const seenAlerts = new Set();

	function showBackorderAlert(data) {
		if (!data || typeof data !== "object") {
			return;
		}
		const alertId = data.alert_id || `${data.voucher_no || ""}:${data.item_code || ""}:${data.warehouse || ""}`;
		if (seenAlerts.has(alertId)) {
			return;
		}
		seenAlerts.add(alertId);
		if (seenAlerts.size > 100) {
			const first = seenAlerts.values().next().value;
			seenAlerts.delete(first);
		}

		const esc = frappe.utils.escape_html;
		const receivedQty = data.received_qty ?? data.recived_qty ?? 0;
		const details = {
			"Item Code": data.item_code || "",
			"Item Name": data.item_name || "",
			Warehouse: data.warehouse || "",
			"Stock UOM": data.stock_uom || "",
			"Received Quantity": receivedQty,
			"Available Stock": data.actual_qty ?? 0,
			"Free Stock": data.free_qty ?? 0,
			"Pending Sales Orders": data.pending_orders ?? 0,
			"Total Pending Quantity": data.pending_qty ?? 0,
		};

		let summaryRows = "";
		for (const label in details) {
			summaryRows += `
				<tr>
					<th style="width: 38%;">${esc(label)}</th>
					<td>${esc(String(details[label]))}</td>
				</tr>
			`;
		}

		let orderRows = "";
		for (const order of data.orders || []) {
			const soName = String(order.sales_order || "");
			const deliveryDate = order.delivery_date ? frappe.datetime.str_to_user(order.delivery_date) : "-";
			orderRows += `
				<tr>
					<td>
						<a href="/app/sales-order/${encodeURIComponent(soName)}">
							${esc(soName)}
						</a>
					</td>
					<td>${esc(String(order.customer_name || ""))}</td>
					<td>${esc(String(order.pending_qty ?? 0))} ${esc(String(data.stock_uom || ""))}</td>
					<td>${esc(String(deliveryDate))}</td>
				</tr>
			`;
		}

		const dialog = new frappe.ui.Dialog({
			title: "Furniture360 — Backorder Stock Available",
			size: "large",
			fields: [{ fieldname: "details", fieldtype: "HTML" }],
			primary_action_label: "Close",
			primary_action() {
				dialog.hide();
			},
		});

		const timestamp = String(data.created_at || "").split(".")[0];
		dialog.fields_dict.details.$wrapper.html(`
			<div class="mb-3">
				<h4 style="margin-bottom: 4px;">${esc(String(data.item_name || data.item_code || ""))}</h4>
				<div class="text-muted small">
					Stock Receipt: ${esc(String(data.voucher_type || ""))} ${esc(String(data.voucher_no || ""))}
				</div>
			</div>
			<table class="table table-bordered table-sm">${summaryRows}</table>
			<h5 class="mt-3">Pending Sales Orders</h5>
			<table class="table table-bordered table-sm">
				<thead>
					<tr>
						<th>Sales Order</th>
						<th>Customer</th>
						<th>Pending Qty</th>
						<th>Delivery Date</th>
					</tr>
				</thead>
				<tbody>${orderRows}</tbody>
			</table>
			<small class="text-muted">Recorded at: ${esc(timestamp)}</small>
		`);
		dialog.show();
	}

	function bindBackorderListener() {
		if (!frappe?.realtime?.socket || window.__f360_backorder_bound) {
			return Boolean(window.__f360_backorder_bound);
		}
		if (typeof frappe.realtime.off === "function") {
			frappe.realtime.off("f360_backorder_alert", showBackorderAlert);
		}
		frappe.realtime.on("f360_backorder_alert", showBackorderAlert);
		window.__f360_backorder_bound = true;
		return true;
	}

	let attempts = 0;
	const timer = setInterval(() => {
		if (bindBackorderListener() || ++attempts >= 60) {
			clearInterval(timer);
		}
	}, 500);
})();

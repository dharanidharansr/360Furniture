frappe.ui.form.on("Delivery Note", {
	refresh(frm) {
		if (
			frm.is_new()
			|| frm.doc.docstatus === 2
			|| frm.doc.company !== "Furniture360"
			|| frm.doc.is_return
		) {
			return;
		}

		frappe.call({
			method: "furniture360.api.dispatch_evidence.get_dispatch_evidence_for_dn",
			args: { delivery_note: frm.doc.name },
			callback(r) {
				if (frm.is_new() || frm.doc.docstatus === 2) {
					return;
				}
				const existing = r.message;
				if (existing) {
					frm.add_custom_button(__("View Dispatch Evidence"), () => {
						frappe.set_route("Form", "Dispatch Evidence", existing);
					});
				} else if (frm.doc.docstatus === 0) {
					frm.add_custom_button(__("Create Dispatch Evidence"), () => {
						frappe.call({
							method: "furniture360.api.dispatch_evidence.create_dispatch_evidence",
							args: { delivery_note: frm.doc.name },
							freeze: true,
							freeze_message: __("Creating Dispatch Evidence..."),
							callback(res) {
								if (res.message) {
									frappe.set_route("Form", "Dispatch Evidence", res.message);
								}
							},
						});
					});
				}
			},
		});
	},
});

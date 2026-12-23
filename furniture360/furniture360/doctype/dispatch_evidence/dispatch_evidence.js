function configureChecklistGrid(frm) {
	const grid = frm.fields_dict.packing_checklist?.grid;
	if (!grid) {
		return;
	}
	grid.cannot_add_rows = true;
	grid.cannot_delete_rows = true;
	frm.set_df_property("packing_checklist", "cannot_add_rows", 1);
	frm.set_df_property("packing_checklist", "cannot_delete_rows", 1);

	const isApproved = Boolean(frm.doc.packing_approved && frm.doc.released_by);
	if (Array.isArray(grid.docfields) && grid.docfields.some((d) => d.fieldname === "outcome")) {
		grid.update_docfield_property("check_description", "read_only", 1);
		grid.update_docfield_property("outcome", "read_only", isApproved ? 1 : 0);
		grid.update_docfield_property("remarks", "read_only", isApproved ? 1 : 0);
	}
	grid.refresh();

	if (grid.wrapper) {
		grid.wrapper
			.find(".grid-add-row, .grid-remove-rows, .grid-remove-all-rows, .grid-duplicate-row, .sortable-handle")
			.hide();
	}
}

frappe.ui.form.on("Dispatch Evidence", {
	refresh(frm) {
		configureChecklistGrid(frm);
	},
	packing_approved(frm) {
		configureChecklistGrid(frm);
	},
});

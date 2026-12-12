frappe.ui.form.on("TD Payment", {
	setup(frm) {
		frm.set_query("booking", () => ({ filters: { status: ["!=", "Quotation"] } }));
	},
	refresh(frm) {
		if (frm.doc.docstatus === 1) frm.add_custom_button(__("Receipt"), () => frappe.utils.print("TD Payment", frm.doc.name, "TD Payment Receipt"), __("View"));
	},
});

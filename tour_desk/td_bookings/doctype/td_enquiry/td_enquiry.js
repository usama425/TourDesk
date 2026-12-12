frappe.ui.form.on("TD Enquiry", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.booking) frm.add_custom_button(__("Booking"), () => frappe.set_route("Form", "TD Booking", frm.doc.booking), __("View"));
		if (!frm.doc.booking && !["Won", "Lost"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Quote a Departure"), () =>
				frappe.prompt(
					{ fieldname: "departure", fieldtype: "Link", options: "TD Departure", label: __("Departure"), reqd: 1, get_query: () => ({ filters: { status: ["in", ["Open", "Guaranteed"]], package: frm.doc.package || undefined } }) },
					(v) => frm.call("make_booking", v).then((r) => frappe.set_route("Form", "TD Booking", r.message)),
					__("Quote a Departure")
				)
			).addClass("btn-primary");
		}
	},
});

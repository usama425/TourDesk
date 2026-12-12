frappe.ui.form.on("TD Departure", {
	refresh(frm) {
		if (frm.is_new()) return;
		const s = frm.doc.status;
		if (["Open", "Guaranteed"].includes(s)) frm.add_custom_button(__("New Booking"), () => frappe.new_doc("TD Booking", { departure: frm.doc.name })).addClass("btn-primary");
		frm.add_custom_button(__("Bookings"), () => frappe.set_route("List", "TD Booking", { departure: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Rooming List"), () => tour_desk.rooming(frm), __("View"));
		frm.add_custom_button(__("Rooming List (Print)"), () => frappe.utils.print("TD Departure", frm.doc.name, "TD Rooming List"), __("View"));
		frm.add_custom_button(__("Departure Board"), () => frappe.set_route("td-departure-board"), __("View"));
		frm.add_custom_button(__("Costs from Package"), () => frm.call("build_costs").then(() => frm.reload_doc()), __("Actions"));
		if (["Open", "Guaranteed", "Full"].includes(s)) frm.add_custom_button(__("Close Sales"), () => frm.call("close_sales").then(() => frm.reload_doc()), __("Actions"));
		if (s === "Closed") frm.add_custom_button(__("Reopen Sales"), () => frm.call("reopen").then(() => frm.reload_doc()), __("Actions"));
		if (!["Cancelled", "Departed"].includes(s)) {
			frm.add_custom_button(__("Cancel Departure"), () =>
				frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason (sent to no one, kept on the bookings)"), reqd: 1 }, (v) =>
					frm.call("cancel_departure", v).then((r) => {
						frappe.msgprint(__("{0} bookings cancelled without charge. Refund what they paid.", [r.message]));
						frm.reload_doc();
					})
				)
			, __("Actions"));
		}
		const pct = frm.doc.capacity ? Math.round((100 * (frm.doc.seats_booked || 0)) / frm.doc.capacity) : 0;
		frm.dashboard.add_progress(__("Seats"), pct, __("{0} of {1} booked, {2} left", [frm.doc.seats_booked || 0, frm.doc.capacity || 0, frm.doc.seats_available || 0]));
	},
});

tour_desk.rooming = (frm) =>
	frm.call("rooming_list").then((r) => {
		const rows = r.message || [];
		frappe.msgprint({
			title: __("Rooming List"),
			wide: true,
			message: tour_desk.table(
				[
					{ label: __("Room"), html: (x) => tour_desk.e(__(x.room)) },
					{ label: __("Traveller"), field: "full_name" },
					{ label: __("Type"), html: (x) => tour_desk.e(__(x.traveller_type)) },
					{ label: __("Booking"), html: (x) => tour_desk.link("TD Booking", x.booking, x.customer_name) },
					{ label: __("Passport"), html: (x) => `${tour_desk.e(x.passport_number || "")} ${x.passport_ok ? "" : tour_desk.pill("Check", "red")}` },
				],
				rows,
				__("No confirmed travellers yet.")
			),
		});
	});

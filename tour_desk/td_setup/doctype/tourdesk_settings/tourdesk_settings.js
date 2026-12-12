frappe.ui.form.on("TourDesk Settings", {
	refresh(frm) {
		frm.add_custom_button(__("Load Demo Data"), () =>
			frappe.confirm(__("Create demo destinations, suppliers, packages with itineraries, departures, travellers, enquiries, bookings and payments?"), () =>
				frappe.call({ method: "tour_desk.api.load_demo", freeze: true, freeze_message: __("Creating demo data...") }).then((r) => frappe.msgprint(r.message))
			)
		);
		frm.add_custom_button(__("Run Scheduled Checks Now"), () => frappe.call({ method: "tour_desk.api.run_checks", freeze: true }).then(() => frappe.show_alert({ message: __("Done"), indicator: "green" })));
		frm.add_custom_button(__("Tour Catalogue"), () => window.open("/tours"));
	},
});

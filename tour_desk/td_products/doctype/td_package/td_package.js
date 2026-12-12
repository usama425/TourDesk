frappe.ui.form.on("TD Package", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.published) frm.add_custom_button(__("View on Website"), () => window.open(`/tours/${encodeURIComponent(frm.doc.name)}`), __("View"));
		frm.add_custom_button(__("Departures"), () => frappe.set_route("List", "TD Departure", { package: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Schedule Departures"), () =>
			frappe.prompt(
				[
					{ fieldname: "start", fieldtype: "Date", label: __("First Departure"), reqd: 1 },
					{ fieldname: "every_days", fieldtype: "Int", label: __("Every (days)"), default: 7, reqd: 1 },
					{ fieldname: "count", fieldtype: "Int", label: __("How Many"), default: 4, reqd: 1 },
				],
				(v) => frm.call("schedule_departures", v).then(() => frappe.set_route("List", "TD Departure", { package: frm.doc.name })),
				__("Schedule Departures")
			)
		);
		if (frm.doc.cost_per_person) frm.dashboard.set_headline_alert(`${__("Cost per person")}: ${tour_desk.money(frm.doc.cost_per_person, frm.doc.currency)} · ${__("margin")} ${tour_desk.pct(frm.doc.margin_pct)}`);
	},
	nights(frm) {
		frm.set_value("days", (frm.doc.nights || 0) + 1);
	},
});

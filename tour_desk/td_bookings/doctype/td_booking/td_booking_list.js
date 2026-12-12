frappe.listview_settings["TD Booking"] = {
	add_fields: ["status", "payment_state"],
	get_indicator(doc) {
		if (doc.payment_state === "Overdue" && doc.status === "Confirmed") return [__("Overdue"), "red", "payment_state,=,Overdue"];
		return tour_desk.indicator(doc.status);
	},
};

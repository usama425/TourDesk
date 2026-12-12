frappe.listview_settings["TD Departure"] = {
	add_fields: ["status"],
	get_indicator: (doc) => tour_desk.indicator(doc.status),
	onload(list) {
		list.page.add_inner_button(__("Departure Board"), () => frappe.set_route("td-departure-board"));
	},
};

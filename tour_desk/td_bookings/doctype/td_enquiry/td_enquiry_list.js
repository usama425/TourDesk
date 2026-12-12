frappe.listview_settings["TD Enquiry"] = {
	add_fields: ["status"],
	get_indicator: (doc) => tour_desk.indicator(doc.status),
};

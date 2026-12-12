frappe.query_reports["TD Passport Check"] = {
	filters: [
		{ fieldname: "days", label: __("Departing within (days)"), fieldtype: "Int", default: 90 },
		{ fieldname: "package", label: __("Package"), fieldtype: "Link", options: "TD Package" },
	],
};

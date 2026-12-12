frappe.query_reports["TD Booking Register"] = {
	filters: [
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.month_start(), reqd: 1 },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
		{ fieldname: "package", label: __("Package"), fieldtype: "Link", options: "TD Package" },
		{ fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nQuotation\nOn Hold\nConfirmed\nFully Paid\nTravelled\nCancelled" },
		{ fieldname: "agent", label: __("Agent"), fieldtype: "Link", options: "TD Agent" },
	],
};

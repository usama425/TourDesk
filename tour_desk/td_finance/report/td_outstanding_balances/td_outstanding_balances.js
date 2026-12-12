frappe.query_reports["TD Outstanding Balances"] = {
	filters: [
		{ fieldname: "package", label: __("Package"), fieldtype: "Link", options: "TD Package" },
		{ fieldname: "agent", label: __("Agent"), fieldtype: "Link", options: "TD Agent" },
	],
};

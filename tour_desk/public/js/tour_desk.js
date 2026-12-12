frappe.provide("tour_desk");

// where the desk lives: /desk from Frappe v16, /app before
tour_desk.desk = "/desk";

tour_desk.COLORS = {
	Quotation: "gray",
	"On Hold": "orange",
	Confirmed: "blue",
	"Fully Paid": "green",
	Travelled: "gray",
	Cancelled: "red",
	Open: "blue",
	Guaranteed: "green",
	Full: "purple",
	Closed: "gray",
	Departed: "gray",
	New: "orange",
	Contacted: "blue",
	Quoted: "purple",
	Won: "green",
	Lost: "red",
	Draft: "gray",
	Submitted: "green",
	Active: "green",
	Expired: "red",
	Valid: "green",
	Overdue: "red",
	Due: "orange",
	Paid: "green",
};

tour_desk.e = (value) => frappe.utils.escape_html(value == null ? "" : String(value));

tour_desk.call = (method, args) => frappe.xcall(`tour_desk.api.${method}`, args || {});

tour_desk.num = (value, decimals = 3) => (value == null || value === "" ? "—" : format_number(value, null, decimals));

tour_desk.pct = (value, decimals = 1) => (value == null ? "—" : `${flt(value, decimals)}%`);

tour_desk.money = (value, currency) => format_currency(value || 0, currency || frappe.defaults.get_default("currency"));

tour_desk.pill = (text, color) =>
	`<span class="indicator-pill ${color || tour_desk.COLORS[text] || "gray"}">${tour_desk.e(__(text))}</span>`;

tour_desk.indicator = (status, field = "status") => [__(status), tour_desk.COLORS[status] || "gray", `${field},=,${status}`];

tour_desk.url = (doctype, name) => `${tour_desk.desk}/${frappe.router.slug(doctype)}${name ? "/" + encodeURIComponent(name) : ""}`;

tour_desk.link = (doctype, name, label) => `<a href="${tour_desk.url(doctype, name)}">${tour_desk.e(label || name)}</a>`;

tour_desk.kpi = (label, value, color, href) => `
	<a class="td-kpi ${color || ""}" ${href ? `href="${href}"` : ""}>
		<div class="td-kpi-value">${value}</div>
		<div class="td-kpi-label">${tour_desk.e(label)}</div>
	</a>`;

tour_desk.table = (columns, rows, empty) => {
	if (!rows.length) return `<div class="td-empty">${tour_desk.e(empty || __("Nothing here yet."))}</div>`;
	const head = columns.map((c) => `<th class="${c.num ? "num" : ""}">${tour_desk.e(c.label)}</th>`).join("");
	const body = rows
		.map((r) => `<tr>${columns.map((c) => `<td class="${c.num ? "num" : ""}">${c.html ? c.html(r) : tour_desk.e(r[c.field])}</td>`).join("")}</tr>`)
		.join("");
	return `<table class="td-table"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
};

// call a whitelisted method of a saved document (from pages that do not hold the form)
tour_desk.doc_call = (doctype, name, method, args) =>
	frappe.xcall("run_doc_method", { dt: doctype, dn: name, method, args: JSON.stringify(args || {}) });

frappe.pages["td-departure-board"].on_page_load = (wrapper) => {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Departure Board"), single_column: true });
	wrapper.board = new tour_desk.DepartureBoard(page);
};

frappe.pages["td-departure-board"].on_page_show = (wrapper) => wrapper.board && wrapper.board.load();

tour_desk.DepartureBoard = class DepartureBoard {
	constructor(page) {
		this.page = page;
		this.start = frappe.datetime.month_start();
		this.destination = page.add_field({ fieldname: "destination", label: __("Destination"), fieldtype: "Link", options: "TD Destination", change: () => this.load() });
		page.add_inner_button(__("Previous"), () => this.shift(-3));
		page.add_inner_button(__("Next"), () => this.shift(3));
		page.set_primary_action(__("New Departure"), () => frappe.new_doc("TD Departure"), "add");
		this.$root = $(`<div class="td-board"></div>`).appendTo(page.main);
	}

	shift(months) {
		this.start = frappe.datetime.add_months(this.start, months);
		this.load();
	}

	months() {
		return [0, 1, 2].map((i) => frappe.datetime.add_months(this.start, i));
	}

	load() {
		const end = frappe.datetime.add_days(frappe.datetime.add_months(this.start, 3), -1);
		tour_desk.call("departure_board", { from_date: this.start, to_date: end, destination: this.destination.get_value() || null }).then((rows) => {
			this.rows = rows;
			this.render();
		});
	}

	render() {
		const e = tour_desk.e;
		const months = this.months();
		const key = (d) => String(d).slice(0, 7);
		const packages = {};
		for (const r of this.rows) {
			packages[r.package] = packages[r.package] || { name: r.package_name, cells: {} };
			(packages[r.package].cells[key(r.departure_date)] = packages[r.package].cells[key(r.departure_date)] || []).push(r);
		}
		const head = months.map((m) => `<th>${e(moment(m).format("MMMM YYYY"))}</th>`).join("");
		const body = Object.entries(packages)
			.map(([code, p]) => {
				const cells = months
					.map((m) => {
						const deps = (p.cells[key(m)] || [])
							.map((d) => {
								const pct = d.capacity ? Math.min(100, Math.round((100 * (d.seats_booked || 0)) / d.capacity)) : 0;
								return `<a class="td-dep ${(d.status || "").toLowerCase()}" href="${tour_desk.url("TD Departure", d.name)}">
									<div><strong>${e(frappe.datetime.str_to_user(d.departure_date))}</strong> ${tour_desk.pill(d.status)}</div>
									<div class="text-muted">${__("{0} of {1} booked", [d.seats_booked || 0, d.capacity || 0])}${d.min_pax ? " · " + __("min {0}", [d.min_pax]) : ""}</div>
									<div class="td-seats"><div style="width:${pct}%"></div></div>
								</a>`;
							})
							.join("");
						return `<td>${deps}</td>`;
					})
					.join("");
				return `<tr><td><a href="${tour_desk.url("TD Package", code)}"><strong>${e(p.name)}</strong></a><div class="text-muted">${e(code)}</div></td>${cells}</tr>`;
			})
			.join("");
		const total = this.rows.reduce((a, r) => a + (r.seats_booked || 0), 0);
		const cap = this.rows.reduce((a, r) => a + (r.capacity || 0), 0);
		this.$root.html(`
			<div class="td-kpis" style="display:flex; gap:12px; margin-bottom:12px;">
				${tour_desk.kpi(__("Departures"), this.rows.length, "blue")}
				${tour_desk.kpi(__("Seats Booked"), total, "green")}
				${tour_desk.kpi(__("Load"), cap ? Math.round((100 * total) / cap) + "%" : "—", "orange")}
				${tour_desk.kpi(__("Guaranteed"), this.rows.filter((r) => ["Guaranteed", "Full"].includes(r.status)).length, "purple")}
			</div>
			${body ? `<table><thead><tr><th>${__("Package")}</th>${head}</tr></thead><tbody>${body}</tbody></table>` : `<div class="td-empty">${__("No departures in these months.")}</div>`}
		`);
	}
};

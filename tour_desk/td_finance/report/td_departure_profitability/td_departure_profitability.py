# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _

from tour_desk.utils.reports import col, date_range


def execute(filters=None):
	"""Revenue against supplier costs for each departure in the period."""
	filters = frappe._dict(filters or {})
	start, end = date_range(filters)
	query = {
		"departure_date": ["between", [start, frappe.utils.add_days(end, -1)]],
		"status": ["!=", "Cancelled"],
	}
	if filters.get("package"):
		query["package"] = filters.package
	rows = frappe.get_all(
		"TD Departure",
		filters=query,
		fields=[
			"name",
			"package",
			"departure_date",
			"status",
			"seats_booked",
			"revenue",
			"total_cost",
			"margin",
			"margin_pct",
		],
		order_by="departure_date asc",
	)
	for r in rows:
		r.cost_per_traveller = round((r.total_cost or 0) / r.seats_booked, 2) if r.seats_booked else None
		r.revenue_per_traveller = round((r.revenue or 0) / r.seats_booked, 2) if r.seats_booked else None
		r.costed = 1 if r.total_cost else 0
	columns = [
		col("Departure", "name", "Link", 130, "TD Departure"),
		col("Package", "package", "Link", 110, "TD Package"),
		col("Date", "departure_date", "Date", 95),
		col("Status", "status", "Data", 90),
		col("Travellers", "seats_booked", "Int", 85),
		col("Revenue", "revenue", "Currency", 115),
		col("Costs", "total_cost", "Currency", 115),
		col("Margin", "margin", "Currency", 115),
		col("Margin %", "margin_pct", "Percent", 85),
		col("Revenue per Traveller", "revenue_per_traveller", "Currency", 145),
		col("Cost per Traveller", "cost_per_traveller", "Currency", 130),
		col("Costed", "costed", "Check", 70),
	]
	revenue, cost = sum(r.revenue or 0 for r in rows), sum(r.total_cost or 0 for r in rows)
	summary = [
		{"label": _("Revenue"), "value": revenue, "datatype": "Currency", "indicator": "blue"},
		{"label": _("Costs"), "value": cost, "datatype": "Currency", "indicator": "orange"},
		{
			"label": _("Margin"),
			"value": revenue - cost,
			"datatype": "Currency",
			"indicator": "green" if revenue >= cost else "red",
		},
		{"label": _("Not costed yet"), "value": sum(1 for r in rows if not r.costed), "indicator": "gray"},
	]
	return columns, rows, None, None, summary

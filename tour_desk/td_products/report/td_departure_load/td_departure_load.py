# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _

from tour_desk.utils.reports import col, date_range


def execute(filters=None):
	"""Departures in the period: seats sold against capacity and the guarantee size."""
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
			"capacity",
			"min_pax",
			"seats_booked",
			"seats_available",
			"revenue",
		],
		order_by="departure_date asc",
	)
	for r in rows:
		r.load = round(100 * (r.seats_booked or 0) / r.capacity, 1) if r.capacity else 0
		r.to_guarantee = max((r.min_pax or 0) - (r.seats_booked or 0), 0)
		r.holds = frappe.db.sql(
			"select coalesce(sum(pax), 0) from `tabTD Booking` where departure = %s and status = 'On Hold'",
			r.name,
		)[0][0]
	columns = [
		col("Departure", "name", "Link", 130, "TD Departure"),
		col("Package", "package", "Link", 110, "TD Package"),
		col("Date", "departure_date", "Date", 95),
		col("Status", "status", "Data", 95),
		col("Capacity", "capacity", "Int", 80),
		col("Booked", "seats_booked", "Int", 75),
		col("Of Which on Hold", "holds", "Int", 115),
		col("Left", "seats_available", "Int", 60),
		col("Load %", "load", "Percent", 80),
		col("Needed to Guarantee", "to_guarantee", "Int", 140),
		col("Revenue", "revenue", "Currency", 110),
	]
	chart = {
		"data": {
			"labels": [f"{r.package} {r.departure_date}" for r in rows[:20]],
			"datasets": [{"name": _("Load %"), "values": [r.load for r in rows[:20]]}],
		},
		"type": "bar",
		"colors": ["#ea580c"],
	}
	return columns, rows, None, chart if rows else None

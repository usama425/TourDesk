# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _

from tour_desk.utils.reports import col, date_range


def execute(filters=None):
	filters = frappe._dict(filters or {})
	start, end = date_range(filters)
	query = {"creation": ["between", [start, f"{frappe.utils.add_days(end, -1)} 23:59:59"]]}
	for k in ("package", "status", "agent"):
		if filters.get(k):
			query[k] = filters[k]
	rows = frappe.get_all(
		"TD Booking",
		filters=query,
		fields=[
			"name",
			"creation",
			"customer_name",
			"package",
			"departure",
			"departure_date",
			"status",
			"source",
			"agent",
			"pax",
			"total",
			"paid_amount",
			"outstanding",
			"payment_state",
			"balance_due",
			"currency",
		],
		order_by="creation desc",
	)
	for r in rows:
		r.booked_on = r.creation.date()
	columns = [
		col("Booking", "name", "Link", 130, "TD Booking"),
		col("Booked", "booked_on", "Date", 95),
		col("Customer", "customer_name", "Data", 150),
		col("Package", "package", "Link", 110, "TD Package"),
		col("Departure", "departure_date", "Date", 95),
		col("Status", "status", "Data", 95),
		col("Source", "source", "Data", 80),
		col("Agent", "agent", "Link", 110, "TD Agent"),
		col("Seats", "pax", "Int", 60),
		col("Total", "total", "Currency", 105, "currency"),
		col("Paid", "paid_amount", "Currency", 105, "currency"),
		col("Outstanding", "outstanding", "Currency", 105, "currency"),
		col("Payment", "payment_state", "Data", 95),
		col("Balance Due", "balance_due", "Date", 95),
		col("Currency", "currency", "Link", 70, "Currency"),
	]
	live = [r for r in rows if r.status in ("Confirmed", "Fully Paid", "Travelled")]
	summary = [
		{"label": _("Bookings"), "value": len(rows), "indicator": "blue"},
		{"label": _("Confirmed"), "value": len(live), "indicator": "green"},
		{"label": _("Travellers"), "value": sum(r.pax or 0 for r in live), "indicator": "blue"},
		{
			"label": _("Cancelled"),
			"value": sum(1 for r in rows if r.status == "Cancelled"),
			"indicator": "red",
		},
	]
	return columns, rows, None, None, summary

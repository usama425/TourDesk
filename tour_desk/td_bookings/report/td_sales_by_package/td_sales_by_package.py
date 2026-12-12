# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _

from tour_desk.utils.reports import col, date_range


def execute(filters=None):
	"""Bookings made in the period per package: quotes, conversions, travellers, revenue and cancellations."""
	filters = frappe._dict(filters or {})
	start, end = date_range(filters)
	params = {"start": start, "end": end, "destination": filters.get("destination") or ""}
	cond = " and p.destination = %(destination)s" if filters.get("destination") else ""
	rows = frappe.db.sql(
		f"""select b.package, p.package_name, p.destination, count(*) as bookings,
			sum(b.status in ('Confirmed', 'Fully Paid', 'Travelled')) as confirmed,
			sum(b.status = 'Cancelled') as cancelled,
			sum(case when b.status in ('Confirmed', 'Fully Paid', 'Travelled') then b.pax else 0 end) as travellers,
			sum(case when b.status in ('Confirmed', 'Fully Paid', 'Travelled') then b.total else 0 end) as revenue,
			sum(case when b.status = 'Cancelled' then b.cancellation_charge else 0 end) as charges
		from `tabTD Booking` b join `tabTD Package` p on p.name = b.package
		where b.creation >= %(start)s and b.creation < %(end)s{cond}
		group by b.package, p.package_name, p.destination order by revenue desc""",
		params,
		as_dict=True,
	)
	for r in rows:
		r.conversion = round(100 * (r.confirmed or 0) / r.bookings, 1) if r.bookings else 0
		r.per_traveller = round((r.revenue or 0) / r.travellers, 2) if r.travellers else None
	columns = [
		col("Package", "package", "Link", 110, "TD Package"),
		col("Name", "package_name", "Data", 180),
		col("Destination", "destination", "Link", 120, "TD Destination"),
		col("Bookings", "bookings", "Int", 80),
		col("Confirmed", "confirmed", "Int", 85),
		col("Conversion %", "conversion", "Percent", 100),
		col("Travellers", "travellers", "Int", 85),
		col("Revenue", "revenue", "Currency", 120),
		col("Per Traveller", "per_traveller", "Currency", 110),
		col("Cancelled", "cancelled", "Int", 80),
		col("Cancellation Charges", "charges", "Currency", 140),
	]
	chart = {
		"data": {
			"labels": [r.package_name for r in rows[:12]],
			"datasets": [{"name": _("Revenue"), "values": [r.revenue or 0 for r in rows[:12]]}],
		},
		"type": "bar",
		"colors": ["#ea580c"],
	}
	return columns, rows, None, chart if rows else None

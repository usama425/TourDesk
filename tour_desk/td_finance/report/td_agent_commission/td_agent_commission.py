# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe

from tour_desk.utils.reports import col, date_range


def execute(filters=None):
	"""Commission earned by partner agents on bookings that travelled or are confirmed, by departure date."""
	filters = frappe._dict(filters or {})
	start, end = date_range(filters)
	params = {"start": start, "end": end, "agent": filters.get("agent") or ""}
	cond = " and b.agent = %(agent)s" if filters.get("agent") else ""
	rows = frappe.db.sql(
		f"""select b.agent, a.commission_pct, count(*) as bookings, sum(b.pax) as travellers, sum(b.total) as sales,
			sum(b.commission) as commission, sum(case when b.status = 'Travelled' then b.commission else 0 end) as earned
		from `tabTD Booking` b left join `tabTD Agent` a on a.name = b.agent
		where coalesce(b.agent, '') != '' and b.status in ('Confirmed', 'Fully Paid', 'Travelled')
			and b.departure_date >= %(start)s and b.departure_date < %(end)s{cond}
		group by b.agent, a.commission_pct order by commission desc""",
		params,
		as_dict=True,
	)
	for r in rows:
		r.pending = round((r.commission or 0) - (r.earned or 0), 2)
	columns = [
		col("Agent", "agent", "Link", 170, "TD Agent"),
		col("Rate %", "commission_pct", "Percent", 75),
		col("Bookings", "bookings", "Int", 80),
		col("Travellers", "travellers", "Int", 85),
		col("Sales", "sales", "Currency", 120),
		col("Commission", "commission", "Currency", 115),
		col("Earned (Travelled)", "earned", "Currency", 130),
		col("Pending", "pending", "Currency", 110),
	]
	return columns, rows

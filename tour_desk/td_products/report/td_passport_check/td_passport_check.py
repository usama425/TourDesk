# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import add_days, cint, getdate

from tour_desk.utils.reports import col
from tour_desk.utils.settings import today


def execute(filters=None):
	"""Travellers on departures soon whose passport details are missing or expire too early."""
	filters = frappe._dict(filters or {})
	params = {
		"from": today(),
		"to": add_days(today(), cint(filters.get("days") or 90)),
		"package": filters.get("package") or "",
	}
	cond = " and b.package = %(package)s" if filters.get("package") else ""
	rows = frappe.db.sql(
		f"""select b.departure, b.departure_date, b.return_date, b.name as booking, b.customer_name, b.email, b.phone,
			t.full_name, t.traveller_type, t.passport_number, t.passport_expiry
		from `tabTD Booking Traveller` t join `tabTD Booking` b on b.name = t.parent and t.parenttype = 'TD Booking'
		where b.status in ('On Hold', 'Confirmed', 'Fully Paid') and b.departure_date between %(from)s and %(to)s
			and (t.passport_ok = 0 or coalesce(t.passport_number, '') = ''){cond}
		order by b.departure_date, b.name""",
		params,
		as_dict=True,
	)
	for r in rows:
		r.problem = "Missing" if not r.passport_number or not r.passport_expiry else "Expires too soon"
		r.days_to_departure = (getdate(r.departure_date) - today()).days
	columns = [
		col("Departure", "departure", "Link", 130, "TD Departure"),
		col("Date", "departure_date", "Date", 95),
		col("Days Left", "days_to_departure", "Int", 80),
		col("Booking", "booking", "Link", 130, "TD Booking"),
		col("Customer", "customer_name", "Data", 140),
		col("Contact", "email", "Data", 170),
		col("Traveller", "full_name", "Data", 150),
		col("Type", "traveller_type", "Data", 70),
		col("Passport", "passport_number", "Data", 100),
		col("Expires", "passport_expiry", "Date", 95),
		col("Problem", "problem", "Data", 120),
	]
	return columns, rows

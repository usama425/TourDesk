# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import getdate

from tour_desk.utils.reports import col
from tour_desk.utils.settings import today


def execute(filters=None):
	"""Money customers still owe, by how soon (or how long ago) it falls due."""
	filters = frappe._dict(filters or {})
	query = {"outstanding": [">", 0], "status": ["in", ["On Hold", "Confirmed", "Cancelled"]]}
	for k in ("package", "agent"):
		if filters.get(k):
			query[k] = filters[k]
	rows = frappe.get_all(
		"TD Booking",
		filters=query,
		fields=[
			"name",
			"customer_name",
			"email",
			"phone",
			"package",
			"departure_date",
			"status",
			"total",
			"paid_amount",
			"outstanding",
			"deposit_amount",
			"balance_due",
			"currency",
		],
		order_by="balance_due asc",
	)
	day = today()
	for r in rows:
		if r.status == "On Hold" or (r.paid_amount or 0) < (r.deposit_amount or 0):
			r.bucket = _("Deposit due")
			r.days = 0
		else:
			r.days = (day - getdate(r.balance_due)).days if r.balance_due else 0
			r.bucket = (
				_("Overdue")
				if r.days > 0
				else (_("Due within 14 days") if r.days >= -14 else _("Not yet due"))
			)
		if r.status == "Cancelled":
			r.bucket = _("Cancellation charge")
	columns = [
		col("Booking", "name", "Link", 130, "TD Booking"),
		col("Customer", "customer_name", "Data", 150),
		col("Email", "email", "Data", 160),
		col("Package", "package", "Link", 100, "TD Package"),
		col("Departure", "departure_date", "Date", 95),
		col("Status", "status", "Data", 90),
		col("Total", "total", "Currency", 105, "currency"),
		col("Paid", "paid_amount", "Currency", 105, "currency"),
		col("Outstanding", "outstanding", "Currency", 110, "currency"),
		col("Balance Due", "balance_due", "Date", 95),
		col("Days Overdue", "days", "Int", 95),
		col("Bucket", "bucket", "Data", 140),
		col("Currency", "currency", "Link", 70, "Currency"),
	]
	summary = [
		{
			"label": _("Outstanding"),
			"value": sum(r.outstanding for r in rows),
			"datatype": "Currency",
			"indicator": "blue",
		},
		{
			"label": _("Overdue"),
			"value": sum(r.outstanding for r in rows if r.days > 0 and r.status != "Cancelled"),
			"datatype": "Currency",
			"indicator": "red",
		},
	]
	return columns, rows, None, None, summary

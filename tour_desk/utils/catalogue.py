"""Packages and departures: costs and margins, season prices, seats and departure status."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate, now_datetime

from tour_desk.utils import inventory, pricing
from tour_desk.utils.settings import default_currency, setting_int, today


def validate_package(doc) -> None:
	doc.code = (doc.code or "").strip().upper().replace(" ", "-")
	doc.currency = doc.currency or default_currency()
	if cint(doc.nights) < 0:
		frappe.throw(_("Nights cannot be negative."))
	doc.days = cint(doc.nights) + 1
	if cint(doc.min_pax) > cint(doc.max_pax) and cint(doc.max_pax):
		frappe.throw(_("The guarantee size cannot be more than the seats."))
	days = [cint(d.day) for d in doc.itinerary]
	if len(days) != len(set(days)):
		frappe.throw(_("Each itinerary day can appear only once."))
	if days and max(days) > doc.days:
		frappe.throw(
			_("The itinerary has day {0} but the package lasts {1} days.").format(max(days), doc.days)
		)
	doc.itinerary.sort(key=lambda d: cint(d.day))
	for i, d in enumerate(doc.itinerary, 1):
		d.idx = i
	for s in doc.seasons:
		if getdate(s.from_date) > getdate(s.to_date):
			frappe.throw(_("Season row {0} ends before it starts.").format(s.idx))
	doc.cost_per_person = cost_per_person(doc)
	doc.margin_pct = (
		round(100 * (flt(doc.price_twin) - doc.cost_per_person) / flt(doc.price_twin), 1)
		if flt(doc.price_twin)
		else 0
	)


def cost_per_person(doc) -> float:
	"""What one traveller sharing a twin room costs: per-person costs, half a room, a share of group costs."""
	group = max(cint(doc.min_pax), 1)
	total = 0.0
	for c in doc.components:
		nights = cint(c.nights) or 1
		if c.cost_basis == "Per Room":
			total += flt(c.unit_cost) * nights / 2
		elif c.cost_basis == "Per Group":
			total += flt(c.unit_cost) / group
		else:
			total += flt(c.unit_cost) * (cint(c.nights) or 1)
	return round(total, 2)


def season_rows(package: str) -> list[dict]:
	return [
		{"from_date": getdate(s.from_date), "to_date": getdate(s.to_date), "pct": flt(s.pct)}
		for s in frappe.get_all(
			"TD Season Rate",
			filters={"parent": package, "parenttype": "TD Package"},
			fields=["from_date", "to_date", "pct"],
			order_by="idx",
		)
	]


def validate_departure(doc) -> None:
	package = frappe.get_cached_doc("TD Package", doc.package)
	doc.return_date = add_days(doc.departure_date, cint(package.nights))
	if not doc.capacity:
		doc.capacity = cint(package.max_pax)
	if not doc.min_pax:
		doc.min_pax = cint(package.min_pax)
	doc.season_pct = pricing.season_pct(getdate(doc.departure_date), season_rows(doc.package))
	if doc.early_bird_deadline and getdate(doc.early_bird_deadline) > getdate(doc.departure_date):
		frappe.throw(_("The early-bird deadline must be before departure."))
	for c in doc.costs:
		c.amount = round(flt(c.quantity) * flt(c.unit_cost), 2)
	doc.total_cost = round(sum(flt(c.amount) for c in doc.costs), 2)
	if not doc.is_new():
		booked = seats(doc.name)
		if cint(doc.capacity) < booked:
			frappe.throw(_("{0} seats are already booked; the capacity cannot be lower.").format(booked))
	money(doc)
	doc.seats_booked = seats(doc.name) if not doc.is_new() else 0
	doc.seats_available = max(cint(doc.capacity) - cint(doc.seats_booked), 0)
	doc.status = inventory.status(
		cint(doc.capacity),
		cint(doc.seats_booked),
		cint(doc.min_pax),
		getdate(doc.departure_date),
		today(),
		doc.status or "Open",
	)


def bookings_of(departure: str) -> list[dict]:
	return frappe.get_all(
		"TD Booking",
		filters={"departure": departure, "docstatus": ["<", 2]},
		fields=["name", "status", "pax", "hold_until", "total", "cancellation_charge"],
	)


def seats(departure: str) -> int:
	return inventory.seats_taken(bookings_of(departure), now_datetime())


def money(doc) -> None:
	if doc.is_new():
		doc.revenue = 0
	else:
		rows = bookings_of(doc.name)
		doc.revenue = round(
			sum(flt(b.total) for b in rows if b.status in ("Confirmed", "Fully Paid", "Travelled"))
			+ sum(flt(b.cancellation_charge) for b in rows if b.status == "Cancelled"),
			2,
		)
	doc.margin = round(flt(doc.revenue) - flt(doc.total_cost), 2)
	doc.margin_pct = round(100 * doc.margin / flt(doc.revenue), 1) if flt(doc.revenue) else 0


def refresh(departure: str) -> None:
	"""Recount seats, status and money after a booking changes."""
	doc = frappe.get_doc("TD Departure", departure)
	booked = seats(departure)
	money(doc)
	status = inventory.status(
		cint(doc.capacity), booked, cint(doc.min_pax), getdate(doc.departure_date), today(), doc.status
	)
	frappe.db.set_value(
		"TD Departure",
		departure,
		{
			"seats_booked": booked,
			"seats_available": max(cint(doc.capacity) - booked, 0),
			"status": status,
			"revenue": doc.revenue,
			"margin": doc.margin,
			"margin_pct": doc.margin_pct,
		},
		update_modified=False,
	)


def build_costs(doc) -> None:
	"""Cost lines from the package components for the travellers actually booked (or the guarantee size)."""
	package = frappe.get_doc("TD Package", doc.package)
	travellers = frappe.get_all(
		"TD Booking Traveller",
		filters={
			"parenttype": "TD Booking",
			"parent": [
				"in",
				[
					b.name
					for b in bookings_of(doc.name)
					if b.status in ("Confirmed", "Fully Paid", "Travelled")
				]
				or [""],
			],
		},
		fields=["traveller_type as type", "room"],
	)
	pax = pricing.paying(travellers) or cint(doc.min_pax)
	need = pricing.rooms(travellers) if travellers else {"Single": 0, "Twin": -(-pax // 2), "Triple": 0}
	room_count = need["Single"] + need["Twin"] + need["Triple"]
	doc.costs = []
	for c in package.components:
		nights = cint(c.nights) or 1
		if c.cost_basis == "Per Room":
			qty = room_count * nights
		elif c.cost_basis == "Per Group":
			qty = 1
		else:
			qty = pax * (cint(c.nights) or 1)
		doc.append(
			"costs",
			{
				"supplier": c.supplier,
				"description": c.description or _(c.component_type),
				"quantity": qty,
				"unit_cost": c.unit_cost,
			},
		)


def cancel_departure(doc, reason: str) -> int:
	"""Cancel a departure and every live booking on it with no charge."""
	from tour_desk.utils import bookings

	count = 0
	for b in bookings_of(doc.name):
		if b.status in ("Quotation", "On Hold", "Confirmed", "Fully Paid"):
			bookings.cancel(
				frappe.get_doc("TD Booking", b.name), _("Departure cancelled: {0}").format(reason), waive=True
			)
			count += 1
	doc.db_set({"status": "Cancelled", "cancel_reason": reason})
	return count


def board(from_date, to_date, destination: str | None = None) -> list[dict]:
	"""Departures in a period with their seats, for the departure board."""
	filters = {"departure_date": ["between", [getdate(from_date), getdate(to_date)]]}
	if destination:
		filters["package"] = [
			"in",
			frappe.get_all("TD Package", filters={"destination": destination}, pluck="name") or [""],
		]
	rows = frappe.get_all(
		"TD Departure",
		filters=filters,
		fields=[
			"name",
			"package",
			"departure_date",
			"return_date",
			"status",
			"capacity",
			"seats_booked",
			"seats_available",
			"min_pax",
		],
		order_by="departure_date asc",
	)
	names = {
		p.name: p.package_name
		for p in frappe.get_all(
			"TD Package",
			filters={"name": ["in", list({r.package for r in rows}) or [""]]},
			fields=["name", "package_name"],
		)
	}
	for r in rows:
		r.package_name = names.get(r.package, r.package)
	return rows


def close_past() -> int:
	"""Daily: departures whose date has come are marked Departed."""
	count = 0
	for d in frappe.get_all(
		"TD Departure",
		filters={"status": ["in", ["Open", "Guaranteed", "Full"]], "departure_date": ["<=", today()]},
		pluck="name",
	):
		frappe.db.set_value("TD Departure", d, "status", "Departed", update_modified=False)
		count += 1
	return count


def low_departures(days: int | None = None) -> list[dict]:
	"""Departures soon that are not yet guaranteed."""
	days = days or setting_int("balance_days", 45)
	return frappe.get_all(
		"TD Departure",
		filters={"status": "Open", "departure_date": ["between", [today(), add_days(today(), days)]]},
		fields=["name", "package", "departure_date", "seats_booked", "min_pax"],
	)

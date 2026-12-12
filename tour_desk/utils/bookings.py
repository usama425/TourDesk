"""Bookings: travellers, prices, seat holds, confirmation, payments, cancellation and the customer's link."""

import secrets
from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import cint, flt, get_datetime, getdate, now_datetime

from tour_desk.utils import catalogue, inventory, pricing, travel
from tour_desk.utils.settings import default_currency, hash_token, setting, setting_float, setting_int, today

LIVE = ("On Hold", "Confirmed", "Fully Paid")


# ---------------------------------------------------------------- pricing
def package_prices(package) -> dict:
	return {
		"twin": package.price_twin,
		"single_supplement": package.single_supplement,
		"triple_reduction": package.triple_reduction,
		"child": package.child_price if package.child_price is not None else package.price_twin,
		"child_no_bed": package.child_no_bed_price if flt(package.child_no_bed_price) else None,
		"infant": package.infant_price,
	}


def promo(doc, pax: int) -> dict | None:
	if not doc.promo_code:
		return None
	p = frappe.get_cached_doc("TD Promo Code", doc.promo_code)
	day = booked_on(doc)
	problems = []
	if not p.is_active:
		problems.append(_("it is not active"))
	if (p.valid_from and day < getdate(p.valid_from)) or (p.valid_to and day > getdate(p.valid_to)):
		problems.append(_("it is not valid on {0}").format(frappe.format_value(day, {"fieldtype": "Date"})))
	if p.package and p.package != doc.package:
		problems.append(_("it is for {0}").format(p.package))
	used = cint(p.times_used) - (1 if doc.status in ("Confirmed", "Fully Paid", "Travelled") else 0)
	if cint(p.max_uses) and used >= cint(p.max_uses):
		problems.append(_("it has been used up"))
	if problems:
		frappe.throw(_("Promo code {0} cannot be used: {1}.").format(p.code, "; ".join(problems)))
	return {"kind": p.kind, "value": p.value, "min_pax": p.min_pax}


def booked_on(doc):
	"""The day the booking was made: early-bird offers and the payment schedule count from it."""
	if doc.get("__islocal") or not doc.get("creation"):
		return today()
	return getdate(doc.creation)


def validate(doc) -> None:
	dep = frappe.get_doc("TD Departure", doc.departure)
	if doc.is_new() and dep.status in ("Cancelled", "Closed", "Departed"):
		frappe.throw(_("Departure {0} is {1}.").format(dep.name, _(dep.status)))
	package = frappe.get_cached_doc("TD Package", dep.package)
	doc.package, doc.departure_date, doc.return_date = dep.package, dep.departure_date, dep.return_date
	doc.currency = doc.currency or package.currency or default_currency()
	if doc.status in ("Travelled", "Cancelled"):
		refresh_money(doc)
		return
	set_travellers(doc)
	price(doc, dep, package)
	refresh_money(doc)


def set_travellers(doc) -> None:
	child_age, infant_age = setting_int("child_age", 12), setting_int("infant_age", 2)
	months = setting_int("passport_months", 6)
	ret = getdate(doc.return_date)
	for t in doc.travellers:
		if t.traveller:
			p = (
				frappe.db.get_value(
					"TD Traveller",
					t.traveller,
					["full_name", "date_of_birth", "passport_number", "passport_expiry"],
					as_dict=True,
				)
				or {}
			)
			t.full_name = t.full_name or p.get("full_name")
			t.date_of_birth = t.date_of_birth or p.get("date_of_birth")
			t.passport_number = t.passport_number or p.get("passport_number")
			t.passport_expiry = t.passport_expiry or p.get("passport_expiry")
		if t.date_of_birth:
			t.traveller_type = travel.traveller_type(getdate(t.date_of_birth), ret, child_age, infant_age)
		if t.traveller_type == "Infant":
			t.room = "No Bed"
		elif t.traveller_type == "Adult" and t.room == "No Bed":
			t.room = "Twin"
		t.passport_ok = (
			1
			if travel.passport_ok(getdate(t.passport_expiry) if t.passport_expiry else None, ret, months)
			else 0
		)
	if not any(t.traveller_type == "Adult" for t in doc.travellers):
		frappe.throw(_("A booking needs at least one adult."))


def price(doc, dep, package) -> None:
	party = [{"type": t.traveller_type, "room": t.room} for t in doc.travellers]
	pax = pricing.paying(party)
	early = (
		flt(dep.early_bird_pct)
		if inventory.early_bird_open(
			getdate(dep.early_bird_deadline) if dep.early_bird_deadline else None, booked_on(doc)
		)
		else 0
	)
	for a in doc.addons:
		a.amount = round(flt(a.qty or 1) * flt(a.rate), 2)
	commission = flt(frappe.get_cached_value("TD Agent", doc.agent, "commission_pct")) if doc.agent else 0
	p = pricing.price(
		party,
		package_prices(package),
		adjust_pct=flt(dep.season_pct) + flt(dep.price_adjust_pct),
		early_pct=early,
		group={"size": package.group_size, "pct": package.group_discount_pct}
		if cint(package.group_size)
		else None,
		promo=promo(doc, pax),
		addons=[{"qty": a.qty, "rate": a.rate} for a in doc.addons],
		commission_pct=commission,
	)
	for t, f in zip(doc.travellers, p["fares"], strict=True):
		t.fare = f
	doc.subtotal, doc.early_bird_discount, doc.group_discount = (
		p["subtotal"],
		p["early_bird"],
		p["group_discount"],
	)
	doc.promo_discount, doc.addons_total, doc.total, doc.commission = (
		p["promo_discount"],
		p["addons"],
		p["total"],
		p["commission"],
	)
	doc.pax = pax
	r = pricing.rooms(party)
	parts = [f"{r[k]} {_(k)}" for k in ("Single", "Twin", "Triple") if r[k]]
	if r["unmatched_twin"]:
		parts.append(_("1 twin sharer unmatched"))
	doc.rooms_summary = ", ".join(parts)
	deposit_pct = flt(package.deposit_pct) or setting_float("default_deposit_pct", 25)
	s = pricing.schedule(
		flt(doc.total),
		booked_on(doc),
		getdate(doc.departure_date),
		deposit_pct,
		setting_int("balance_days", 45),
	)
	doc.deposit_amount, doc.deposit_due, doc.balance_due = s["deposit"], s["deposit_due"], s["balance_due"]


def paid(booking: str) -> float:
	rows = frappe.get_all(
		"TD Payment", filters={"booking": booking, "docstatus": 1}, fields=["amount", "payment_type"]
	)
	return round(sum(-flt(r.amount) if r.payment_type == "Refund" else flt(r.amount) for r in rows), 2)


def refresh_money(doc) -> None:
	doc.paid_amount = paid(doc.name) if not doc.is_new() else 0
	if doc.status == "Cancelled":
		doc.outstanding = round(max(flt(doc.cancellation_charge) - flt(doc.paid_amount), 0), 2)
		doc.refund_due = round(max(flt(doc.paid_amount) - flt(doc.cancellation_charge), 0), 2)
		doc.payment_state = "Paid" if not doc.outstanding else "Due"
		return
	doc.outstanding = round(max(flt(doc.total) - flt(doc.paid_amount), 0), 2)
	if doc.status == "Quotation":
		doc.payment_state = ""
		return
	doc.payment_state = pricing.payment_state(
		flt(doc.total),
		flt(doc.paid_amount),
		flt(doc.deposit_amount),
		getdate(doc.balance_due) if doc.balance_due else None,
		today(),
	)


def check_seats(doc) -> None:
	"""Lock the departure row and make sure the party still fits."""
	dep = frappe.db.get_value(
		"TD Departure", doc.departure, ["capacity", "status"], as_dict=True, for_update=True
	)
	others = [b for b in catalogue.bookings_of(doc.departure) if b.name != doc.name]
	booked = inventory.seats_taken(others, now_datetime())
	if not inventory.can_book(cint(dep.capacity), booked, cint(doc.pax), setting_int("overbook_seats")):
		frappe.throw(
			_("Only {0} seats are left on {1}; this booking needs {2}.").format(
				max(cint(dep.capacity) - booked, 0), doc.departure, doc.pax
			)
		)


def after_save(doc) -> None:
	if doc.status in LIVE and doc.has_value_changed("pax"):
		check_seats(doc)
	catalogue.refresh(doc.departure)


# ---------------------------------------------------------------- status changes
def hold(doc, hours: int | None = None) -> None:
	if doc.status not in ("Quotation", "On Hold"):
		frappe.throw(_("Only quotations can be put on hold."))
	check_seats(doc)
	doc.status = "On Hold"
	doc.hold_until = now_datetime() + timedelta(hours=hours or setting_int("hold_hours", 48))
	doc.save(ignore_permissions=True)


def confirm(doc) -> None:
	if doc.status not in ("Quotation", "On Hold"):
		frappe.throw(_("Only quotations and held bookings can be confirmed."))
	if doc.status == "Quotation" or (doc.hold_until and get_datetime(doc.hold_until) < now_datetime()):
		check_seats(doc)
	doc.status = "Confirmed"
	doc.hold_until = None
	register_travellers(doc)
	doc.save(ignore_permissions=True)
	if doc.promo_code:
		frappe.db.set_value(
			"TD Promo Code",
			doc.promo_code,
			"times_used",
			cint(frappe.db.get_value("TD Promo Code", doc.promo_code, "times_used")) + 1,
		)
	refresh_status(doc)
	from tour_desk.utils import erpnext, notify

	notify.confirmation(doc)
	erpnext.booking_invoice(doc)
	bad = [t.full_name for t in doc.travellers if not t.passport_ok]
	if bad:
		frappe.msgprint(
			_("Check the passports of: {0}.").format(", ".join(bad)), indicator="orange", alert=True
		)


def refresh_status(doc) -> None:
	"""After a payment: a deposit confirms a held booking, the full amount marks it paid."""
	doc.reload()
	refresh_money(doc)
	status = doc.status
	if status == "On Hold" and flt(doc.paid_amount) + 0.005 >= flt(doc.deposit_amount):
		confirm(doc)
		return
	if status == "Confirmed" and flt(doc.total) and flt(doc.paid_amount) + 0.005 >= flt(doc.total):
		status = "Fully Paid"
	elif status == "Fully Paid" and flt(doc.paid_amount) + 0.005 < flt(doc.total):
		status = "Confirmed"
	doc.db_set(
		{
			"status": status,
			"paid_amount": doc.paid_amount,
			"outstanding": doc.outstanding,
			"payment_state": doc.payment_state,
			"refund_due": doc.refund_due,
		}
	)
	catalogue.refresh(doc.departure)


def cancel(doc, reason: str | None = None, waive: bool = False) -> dict:
	if doc.status in ("Cancelled", "Travelled"):
		frappe.throw(_("Booking {0} is already {1}.").format(doc.name, _(doc.status)))
	refresh_money(doc)
	if doc.status == "Quotation" or waive:
		result = {"charge_pct": 0, "charge": 0, "refund": flt(doc.paid_amount), "still_owed": 0}
	else:
		policy = frappe.get_cached_value("TD Package", doc.package, "cancellation_policy") or setting(
			"default_policy"
		)
		rules = (
			frappe.get_all(
				"TD Cancellation Rule",
				filters={"parent": policy, "parenttype": "TD Cancellation Policy"},
				fields=["days_before", "charge_pct"],
			)
			if policy
			else []
		)
		days = (getdate(doc.departure_date) - today()).days
		result = pricing.cancellation(
			flt(doc.total), flt(doc.paid_amount), days, rules or [{"days_before": 0, "charge_pct": 100}]
		)
	doc.status = "Cancelled"
	doc.cancelled_on = today()
	doc.cancellation_charge = result["charge"]
	doc.cancel_reason = reason
	doc.hold_until = None
	doc.save(ignore_permissions=True)
	return result


def mark_travelled() -> int:
	"""Daily: confirmed bookings whose trip has ended become Travelled, and travellers' histories are updated."""
	count = 0
	for b in frappe.get_all(
		"TD Booking",
		filters={"status": ["in", ["Confirmed", "Fully Paid"]], "return_date": ["<", today()]},
		fields=["name", "return_date"],
	):
		frappe.db.set_value("TD Booking", b.name, "status", "Travelled", update_modified=False)
		for t in frappe.get_all(
			"TD Booking Traveller",
			filters={"parent": b.name, "parenttype": "TD Booking", "traveller": ["is", "set"]},
			pluck="traveller",
		):
			trips = frappe.db.count(
				"TD Booking Traveller",
				{
					"traveller": t,
					"parenttype": "TD Booking",
					"parent": [
						"in",
						frappe.get_all("TD Booking", filters={"status": "Travelled"}, pluck="name") or [""],
					],
				},
			)
			frappe.db.set_value(
				"TD Traveller", t, {"trips": trips, "last_trip": b.return_date}, update_modified=False
			)
		count += 1
	return count


def expire_holds() -> int:
	count = 0
	for b in frappe.get_all(
		"TD Booking",
		filters={"status": "On Hold", "hold_until": ["<", now_datetime()]},
		fields=["name", "departure"],
	):
		frappe.db.set_value(
			"TD Booking", b.name, {"status": "Quotation", "hold_until": None}, update_modified=False
		)
		frappe.get_doc("TD Booking", b.name).add_comment(
			"Info", _("The seat hold expired; the booking is a quotation again.")
		)
		catalogue.refresh(b.departure)
		count += 1
	return count


def register_travellers(doc) -> None:
	"""Link each traveller row to the traveller register, matching by passport or by name and birth date."""
	for t in doc.travellers:
		if t.traveller or not t.full_name:
			continue
		match = None
		if t.passport_number:
			match = frappe.db.get_value("TD Traveller", {"passport_number": t.passport_number}, "name")
		if not match and t.date_of_birth:
			match = frappe.db.get_value(
				"TD Traveller", {"full_name": t.full_name, "date_of_birth": t.date_of_birth}, "name"
			)
		if not match:
			match = (
				frappe.get_doc(
					{
						"doctype": "TD Traveller",
						"full_name": t.full_name,
						"date_of_birth": t.date_of_birth,
						"passport_number": t.passport_number,
						"passport_expiry": t.passport_expiry,
						"email": doc.email if t.idx == 1 else None,
						"phone": doc.phone if t.idx == 1 else None,
					}
				)
				.insert(ignore_permissions=True)
				.name
			)
		t.traveller = match


# ---------------------------------------------------------------- payments
def validate_payment(doc) -> None:
	b = frappe.db.get_value(
		"TD Booking",
		doc.booking,
		["status", "customer_name", "currency", "outstanding", "refund_due"],
		as_dict=True,
	)
	doc.customer_name = b.customer_name
	doc.currency = doc.currency or b.currency
	if flt(doc.amount) <= 0:
		frappe.throw(_("The amount must be more than zero."))
	if doc.payment_type == "Refund":
		if flt(doc.amount) > paid(doc.booking) + 0.005:
			frappe.throw(_("The refund is more than was paid."))
	elif b.status in ("Cancelled", "Quotation") and not (b.status == "Cancelled" and flt(b.outstanding)):
		frappe.throw(_("Booking {0} is {1}; it takes no payments.").format(doc.booking, _(b.status)))


def after_payment(doc) -> None:
	booking = frappe.get_doc("TD Booking", doc.booking)
	if booking.status == "Cancelled":
		refresh_money(booking)
		booking.db_set(
			{
				"paid_amount": booking.paid_amount,
				"outstanding": booking.outstanding,
				"refund_due": booking.refund_due,
				"payment_state": booking.payment_state,
			}
		)
		catalogue.refresh(booking.departure)
		return
	refresh_status(booking)
	if doc.docstatus == 1 and doc.payment_type != "Refund":
		from tour_desk.utils import notify

		notify.payment_received(doc, booking)


# ---------------------------------------------------------------- the customer's link
def issue_token(doc) -> str:
	"""A fresh link for the customer's manage-my-trip page; only its hash is stored."""
	token = secrets.token_urlsafe(24)
	doc.db_set("access_token", hash_token(token), update_modified=False)
	frappe.flags.tour_desk_links = dict(frappe.flags.tour_desk_links or {}, **{doc.name: token})
	return token


def by_token(token: str):
	if not token or len(token) < 20:
		return None
	name = frappe.db.get_value("TD Booking", {"access_token": hash_token(token)}, "name")
	return frappe.get_doc("TD Booking", name) if name else None


def update_from_customer(doc, rows: list[dict]) -> None:
	"""The customer fills in names, birth dates and passports; the party and rooms stay as booked."""
	if doc.status in ("Cancelled", "Travelled"):
		frappe.throw(_("This booking can no longer be changed."))
	by_name = {t.name: t for t in doc.travellers}
	for r in rows:
		t = by_name.get(r.get("name"))
		if not t:
			continue
		for f in ("full_name", "date_of_birth", "passport_number", "passport_expiry"):
			v = (r.get(f) or "").strip() if isinstance(r.get(f), str) else r.get(f)
			if v:
				t.set(f, v[:140] if isinstance(v, str) else v)
	before = [(t.traveller_type, t.room) for t in doc.travellers]
	doc.flags.ignore_permissions = True
	set_travellers(doc)
	if [(t.traveller_type, t.room) for t in doc.travellers] != before:
		frappe.throw(_("A birth date changes a traveller's type; please contact us to change the booking."))
	doc.save(ignore_permissions=True)


def reminders(days: int = 7) -> int:
	"""Daily: remind customers whose balance falls due within a week, once."""
	from tour_desk.utils import notify

	count = 0
	horizon = frappe.utils.add_days(today(), days)
	for b in frappe.get_all(
		"TD Booking",
		filters={
			"status": "Confirmed",
			"outstanding": [">", 0],
			"balance_due": ["between", [today(), horizon]],
			"email": ["is", "set"],
		},
		pluck="name",
	):
		doc = frappe.get_doc("TD Booking", b)
		if notify.balance_reminder(doc):
			count += 1
	return count

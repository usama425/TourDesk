"""Endpoints for the website (online booking, manage-my-trip), the departure board and the settings buttons."""

import json

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, flt, getdate, validate_email_address

from tour_desk.utils import bookings, catalogue, inventory, pricing
from tour_desk.utils.roles import STAFF, require, require_manager
from tour_desk.utils.settings import keep_writes, run_as, setting, setting_int


def _party(
	adults_twin=0, adults_single=0, adults_triple=0, children=0, children_no_bed=0, infants=0, lead=None
) -> list[dict]:
	rows = []
	for room, n in (("Twin", adults_twin), ("Single", adults_single), ("Triple", adults_triple)):
		rows += [{"traveller_type": "Adult", "room": room} for _i in range(cint(n))]
	rows += [{"traveller_type": "Child", "room": "Twin"} for _i in range(cint(children))]
	rows += [{"traveller_type": "Child", "room": "No Bed"} for _i in range(cint(children_no_bed))]
	rows += [{"traveller_type": "Infant", "room": "No Bed"} for _i in range(cint(infants))]
	for i, r in enumerate(rows):
		r["full_name"] = lead if i == 0 and lead else _("{0} {1}").format(_(r["traveller_type"]), i + 1)
	return rows


def _open_departure(departure: str):
	dep = frappe.db.get_value(
		"TD Departure",
		departure,
		["name", "package", "status", "departure_date", "seats_available"],
		as_dict=True,
	)
	if (
		not dep
		or dep.status not in ("Open", "Guaranteed")
		or not cint(frappe.db.get_value("TD Package", dep.package, "published"))
	):
		frappe.throw(_("This departure cannot be booked online."))
	return dep


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=120, seconds=60 * 60)
def quote(
	departure: str,
	adults_twin=0,
	adults_single=0,
	adults_triple=0,
	children=0,
	children_no_bed=0,
	infants=0,
	promo_code: str | None = None,
):
	"""A price for the website's booking form, without saving anything."""
	dep = _open_departure(departure)
	d = frappe.get_doc("TD Departure", dep.name)
	package = frappe.get_cached_doc("TD Package", d.package)
	party = [
		{"type": r["traveller_type"], "room": r["room"]}
		for r in _party(adults_twin, adults_single, adults_triple, children, children_no_bed, infants)
	]
	if not any(p["type"] == "Adult" for p in party):
		return {"error": _("Add at least one adult.")}
	promo = None
	if promo_code:
		fake = frappe._dict(
			promo_code=promo_code.strip().upper(), package=d.package, status="Quotation", creation=None
		)
		try:
			promo = bookings.promo(fake, pricing.paying(party))
		except frappe.ValidationError as e:
			frappe.clear_messages()
			return {"error": str(e)}
	early = (
		flt(d.early_bird_pct)
		if inventory.early_bird_open(
			getdate(d.early_bird_deadline) if d.early_bird_deadline else None, getdate()
		)
		else 0
	)
	p = pricing.price(
		party,
		bookings.package_prices(package),
		adjust_pct=flt(d.season_pct) + flt(d.price_adjust_pct),
		early_pct=early,
		group={"size": package.group_size, "pct": package.group_discount_pct}
		if cint(package.group_size)
		else None,
		promo=promo,
	)
	p["currency"] = package.currency
	p["seats_left"] = cint(d.seats_available)
	return p


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def book_online(
	departure: str,
	customer_name: str,
	email: str,
	phone: str | None = None,
	adults_twin=0,
	adults_single=0,
	adults_triple=0,
	children=0,
	children_no_bed=0,
	infants=0,
	promo_code: str | None = None,
	special_requests: str | None = None,
):
	if not cint(setting("online_booking", 1)):
		frappe.throw(_("Online booking is closed. Please contact us."))
	dep = _open_departure(departure)
	customer_name = (customer_name or "").strip()[:140]
	if not customer_name or not validate_email_address(email or ""):
		frappe.throw(_("Give your name and a valid email address."))
	rows = _party(
		adults_twin, adults_single, adults_triple, children, children_no_bed, infants, lead=customer_name
	)
	if len(rows) > 20:
		frappe.throw(_("For groups of more than 20, please contact us."))
	with run_as():
		doc = frappe.get_doc(
			{
				"doctype": "TD Booking",
				"departure": dep.name,
				"customer_name": customer_name,
				"email": email.strip(),
				"phone": (phone or "").strip()[:40],
				"source": "Website",
				"promo_code": (promo_code or "").strip().upper() or None,
				"special_requests": (special_requests or "")[:1000],
				"travellers": rows,
			}
		).insert(ignore_permissions=True)
		bookings.hold(doc, setting_int("hold_hours", 48))
		from tour_desk.utils import notify

		token = bookings.issue_token(doc)
		notify.booking_received(doc, frappe.utils.get_url(f"/my-trip/{token}"))
	return {"booking": doc.name, "link": f"/my-trip/{token}"}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=60 * 60)
def trip_travellers(token: str, travellers):
	doc = bookings.by_token(token)
	if not doc:
		frappe.throw(_("This link is not valid."), frappe.PermissionError)
	rows = json.loads(travellers) if isinstance(travellers, str) else travellers
	with run_as():
		bookings.update_from_customer(doc, rows or [])
	keep_writes()
	return {"ok": True}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=60 * 60)
def trip_cancel_request(token: str, reason: str | None = None):
	doc = bookings.by_token(token)
	if not doc:
		frappe.throw(_("This link is not valid."), frappe.PermissionError)
	from tour_desk.utils import notify

	with run_as():
		notify.cancellation_request(doc, (reason or "")[:1000])
	keep_writes()
	return {"ok": True}


@frappe.whitelist()
def departure_board(from_date: str, to_date: str, destination: str | None = None):
	require(*STAFF)
	return catalogue.board(from_date, to_date, destination)


@frappe.whitelist(methods=["POST"])
def run_checks():
	require_manager()
	from tour_desk import tasks

	tasks.daily()
	return _("Scheduled checks done.")


@frappe.whitelist(methods=["POST"])
def load_demo():
	require_manager()
	from tour_desk.utils import demo

	return demo.load()

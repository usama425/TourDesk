"""Integration tests for TourDesk (need a site):
bench --site <site> run-tests --app tour_desk --module tour_desk.tests.test_tour_desk"""

import frappe
from frappe.utils import add_days, getdate, nowdate

try:
	from frappe.tests import IntegrationTestCase
except ImportError:  # Frappe v14
	from frappe.tests.utils import FrappeTestCase as IntegrationTestCase

from tour_desk.utils import bookings, catalogue
from tour_desk.utils.settings import clear_cache

PKG = "_TD-TEST"


def ensure_masters():
	frappe.db.set_single_value(
		"TourDesk Settings",
		{
			"email_confirmations": 0,
			"default_deposit_pct": 25,
			"balance_days": 30,
			"hold_hours": 24,
			"overbook_seats": 0,
			"passport_months": 6,
		},
	)
	clear_cache()
	if not frappe.db.exists("TD Cancellation Policy", "_TD Policy"):
		frappe.get_doc(
			{
				"doctype": "TD Cancellation Policy",
				"policy_name": "_TD Policy",
				"rules": [
					{"days_before": 60, "charge_pct": 10},
					{"days_before": 20, "charge_pct": 50},
					{"days_before": 0, "charge_pct": 100},
				],
			}
		).insert()
	if not frappe.db.exists("TD Destination", "_TD Land"):
		frappe.get_doc({"doctype": "TD Destination", "destination_name": "_TD Land"}).insert()
	if not frappe.db.exists("TD Package", PKG):
		frappe.get_doc(
			{
				"doctype": "TD Package",
				"package_name": "Test Tour",
				"code": PKG,
				"destination": "_TD Land",
				"nights": 3,
				"price_twin": 1000,
				"single_supplement": 200,
				"child_price": 700,
				"infant_price": 50,
				"min_pax": 4,
				"max_pax": 6,
				"group_size": 4,
				"group_discount_pct": 5,
				"cancellation_policy": "_TD Policy",
				"published": 1,
				"itinerary": [{"day": 1, "title": "Arrive"}, {"day": 4, "title": "Leave"}],
				"components": [
					{
						"component_type": "Accommodation",
						"cost_basis": "Per Room",
						"unit_cost": 100,
						"nights": 3,
					},
					{"component_type": "Guide", "cost_basis": "Per Group", "unit_cost": 400},
				],
			}
		).insert()
	if not frappe.db.exists("TD Promo Code", "_TDSAVE"):
		frappe.get_doc(
			{"doctype": "TD Promo Code", "code": "_TDSAVE", "kind": "Amount", "value": 100, "max_uses": 1}
		).insert()


def departure(days_ahead=90, **kw):
	return frappe.get_doc(
		dict(
			{"doctype": "TD Departure", "package": PKG, "departure_date": add_days(nowdate(), days_ahead)},
			**kw,
		)
	).insert()


def booking(dep, rows=None, **kw):
	rows = rows or [
		{"full_name": "A One", "traveller_type": "Adult", "room": "Twin"},
		{"full_name": "B Two", "traveller_type": "Adult", "room": "Twin"},
	]
	return frappe.get_doc(
		dict(
			{
				"doctype": "TD Booking",
				"departure": dep.name,
				"customer_name": rows[0]["full_name"],
				"email": "td@test.example.com",
				"travellers": rows,
			},
			**kw,
		)
	).insert()


def pay(b, amount, kind="Deposit"):
	p = frappe.get_doc(
		{
			"doctype": "TD Payment",
			"booking": b.name,
			"amount": amount,
			"payment_type": kind,
			"payment_date": nowdate(),
		}
	).insert()
	p.submit()
	return p


class TourDeskTestCase(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		ensure_masters()
		self.addCleanup(clear_cache)
		self.addCleanup(setattr, frappe.flags, "tour_desk_today", None)


class TestCatalogue(TourDeskTestCase):
	def test_package_costs(self):
		pkg = frappe.get_doc("TD Package", PKG)
		self.assertEqual(pkg.days, 4)
		self.assertEqual(
			pkg.cost_per_person, 100 * 3 / 2 + 400 / 4
		)  # half a room for three nights, a quarter of the guide
		self.assertEqual(pkg.margin_pct, 75.0)

	def test_departure_defaults(self):
		d = departure(early_bird_deadline=add_days(nowdate(), 10), early_bird_pct=10)
		self.assertEqual((d.capacity, d.min_pax, d.status), (6, 4, "Open"))
		self.assertEqual(getdate(d.return_date), getdate(add_days(d.departure_date, 3)))


class TestBookings(TourDeskTestCase):
	def test_price_and_schedule(self):
		d = departure(early_bird_deadline=add_days(nowdate(), 10), early_bird_pct=10)
		b = booking(
			d,
			[
				{"full_name": "Solo", "traveller_type": "Adult", "room": "Single"},
				{"full_name": "Kid", "traveller_type": "Child", "room": "Twin"},
				{"full_name": "Baby", "traveller_type": "Infant", "room": "Twin"},
			],
		)
		self.assertEqual([t.fare for t in b.travellers], [1200, 700, 50])
		self.assertEqual(b.travellers[2].room, "No Bed")
		self.assertEqual(b.pax, 2)
		self.assertEqual(b.early_bird_discount, 195)
		self.assertEqual(b.total, 1755)
		self.assertEqual(b.deposit_amount, round(1755 * 0.25, 2))
		self.assertEqual(getdate(b.balance_due), getdate(add_days(d.departure_date, -30)))
		self.assertEqual(b.status, "Quotation")
		self.assertEqual(catalogue.seats(d.name), 0)  # quotations hold no seats

	def test_hold_capacity_and_deposit_confirms(self):
		d = departure()
		b1 = booking(d, [{"full_name": f"P{i}", "traveller_type": "Adult", "room": "Twin"} for i in range(4)])
		self.assertEqual(b1.group_discount, 200)
		bookings.hold(b1)
		self.assertEqual(frappe.db.get_value("TD Departure", d.name, "status"), "Guaranteed")
		b2 = booking(d, [{"full_name": f"Q{i}", "traveller_type": "Adult", "room": "Twin"} for i in range(3)])
		with self.assertRaises(frappe.ValidationError):
			bookings.hold(b2)  # 4 + 3 > 6 seats
		b1.reload()
		pay(b1, b1.deposit_amount)
		self.assertEqual(frappe.db.get_value("TD Booking", b1.name, "status"), "Confirmed")
		b1.reload()
		pay(b1, b1.outstanding, "Balance")
		self.assertEqual(
			frappe.db.get_value("TD Booking", b1.name, ["status", "payment_state", "outstanding"]),
			("Fully Paid", "Paid", 0),
		)
		self.assertTrue(
			all(t.traveller for t in frappe.get_doc("TD Booking", b1.name).travellers)
		)  # registered on confirmation

	def test_expired_hold(self):
		d = departure()
		b = booking(d)
		bookings.hold(b, hours=1)
		frappe.db.set_value("TD Booking", b.name, "hold_until", add_days(nowdate(), -1))
		self.assertEqual(catalogue.seats(d.name), 0)
		bookings.expire_holds()
		self.assertEqual(frappe.db.get_value("TD Booking", b.name, "status"), "Quotation")

	def test_promo(self):
		d = departure()
		b = booking(d, promo_code="_TDSAVE")
		self.assertEqual(b.promo_discount, 100)
		bookings.confirm(b)
		with self.assertRaises(frappe.ValidationError):
			booking(d, promo_code="_TDSAVE")  # used up
		frappe.db.set_value("TD Promo Code", "_TDSAVE", "times_used", 0)

	def test_cancellation_charge_and_refund(self):
		d = departure(days_ahead=40)
		b = booking(d)
		bookings.confirm(b)
		b.reload()
		pay(b, 1000)
		b.reload()
		result = bookings.cancel(b, "test")
		self.assertEqual((result["charge_pct"], result["charge"], result["refund"]), (50, 1000, 0))
		b.reload()
		self.assertEqual((b.status, b.outstanding, b.refund_due), ("Cancelled", 0, 0))
		d2 = departure(days_ahead=90)
		b2 = booking(d2)
		bookings.confirm(b2)
		b2.reload()
		pay(b2, 500)
		b2.reload()
		bookings.cancel(b2, "early")
		b2.reload()
		self.assertEqual((b2.cancellation_charge, b2.refund_due), (200, 300))
		pay(b2, 300, "Refund")
		self.assertEqual(frappe.db.get_value("TD Booking", b2.name, "refund_due"), 0)

	def test_passports_and_customer_update(self):
		d = departure(days_ahead=30)
		b = booking(d)
		self.assertFalse(b.travellers[0].passport_ok)
		token = bookings.issue_token(b)
		self.assertEqual(bookings.by_token(token).name, b.name)
		rows = [
			{
				"name": b.travellers[0].name,
				"passport_number": "X123",
				"passport_expiry": str(add_days(nowdate(), 400)),
			}
		]
		bookings.update_from_customer(bookings.by_token(token), rows)
		self.assertEqual(
			frappe.db.get_value(
				"TD Booking Traveller", b.travellers[0].name, ["passport_number", "passport_ok"]
			),
			("X123", 1),
		)
		with self.assertRaises(frappe.ValidationError):
			bookings.update_from_customer(
				bookings.by_token(token),
				[{"name": b.travellers[1].name, "date_of_birth": str(add_days(nowdate(), -400))}],
			)  # would become an infant

	def test_departure_cancel_and_travelled(self):
		d = departure(days_ahead=15)
		b = booking(d)
		bookings.confirm(b)
		self.assertEqual(catalogue.cancel_departure(frappe.get_doc("TD Departure", d.name), "weather"), 1)
		self.assertEqual(
			frappe.db.get_value("TD Booking", b.name, ["status", "cancellation_charge"]), ("Cancelled", 0)
		)
		d2 = departure(days_ahead=10)
		b2 = booking(d2)
		bookings.confirm(b2)
		frappe.db.set_value("TD Booking", b2.name, "return_date", add_days(nowdate(), -1))
		bookings.mark_travelled()
		self.assertEqual(frappe.db.get_value("TD Booking", b2.name, "status"), "Travelled")

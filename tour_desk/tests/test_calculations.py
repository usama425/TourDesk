"""Pure tests for fares, discounts, schedules, cancellations, seats, rooms and travellers (no database needed).

Run with: bench --site <site> run-tests --app tour_desk --module tour_desk.tests.test_calculations
"""

import unittest
from datetime import date, datetime

from tour_desk.utils import inventory, pricing, travel

PRICES = {
	"twin": 1000,
	"single_supplement": 300,
	"triple_reduction": 100,
	"child": 600,
	"child_no_bed": 400,
	"infant": 50,
}


class TestFares(unittest.TestCase):
	def test_fares(self):
		self.assertEqual(pricing.fare("Adult", "Twin", PRICES), 1000)
		self.assertEqual(pricing.fare("Adult", "Single", PRICES), 1300)
		self.assertEqual(pricing.fare("Adult", "Triple", PRICES), 900)
		self.assertEqual(pricing.fare("Child", "Twin", PRICES), 600)
		self.assertEqual(pricing.fare("Child", "No Bed", PRICES), 400)
		self.assertEqual(pricing.fare("Infant", "No Bed", PRICES), 50)

	def test_seasons(self):
		seasons = [
			{"from_date": date(2026, 12, 20), "to_date": date(2027, 1, 5), "pct": 20},
			{"from_date": date(2027, 2, 1), "to_date": date(2027, 2, 28), "pct": -10},
		]
		self.assertEqual(pricing.season_pct(date(2026, 12, 24), seasons), 20)
		self.assertEqual(pricing.season_pct(date(2027, 2, 10), seasons), -10)
		self.assertEqual(pricing.season_pct(date(2027, 3, 1), seasons), 0)

	def test_price(self):
		party = [
			{"type": "Adult", "room": "Twin"},
			{"type": "Adult", "room": "Twin"},
			{"type": "Child", "room": "No Bed"},
			{"type": "Infant", "room": "No Bed"},
		]
		p = pricing.price(
			party, PRICES, adjust_pct=10, early_pct=5, addons=[{"qty": 2, "rate": 30}], commission_pct=10
		)
		self.assertEqual(p["fares"], [1100, 1100, 440, 55])
		self.assertEqual(p["subtotal"], 2695)
		self.assertEqual(p["early_bird"], 134.75)
		self.assertEqual(p["pax"], 3)
		self.assertEqual(p["total"], round(2695 - 134.75 + 60, 2))
		self.assertAlmostEqual(p["commission"], 256.03, delta=0.011)

	def test_group_and_promo(self):
		four = [{"type": "Adult", "room": "Twin"}] * 4
		p = pricing.price(
			four, PRICES, group={"size": 4, "pct": 5}, promo={"kind": "Percent", "value": 10, "min_pax": 2}
		)
		self.assertEqual((p["group_discount"], p["promo_discount"], p["total"]), (200, 380, 3420))
		self.assertEqual(pricing.price(four[:3], PRICES, group={"size": 4, "pct": 5})["group_discount"], 0)
		self.assertEqual(pricing.promo_discount(100, {"kind": "Amount", "value": 150}, 1), 100)
		self.assertEqual(pricing.promo_discount(100, {"kind": "Percent", "value": 10, "min_pax": 3}, 2), 0)


class TestMoney(unittest.TestCase):
	def test_schedule(self):
		s = pricing.schedule(2000, date(2026, 1, 1), date(2026, 6, 1), 25, 45)
		self.assertEqual((s["deposit"], s["balance"], s["balance_due"]), (500, 1500, date(2026, 4, 17)))
		late = pricing.schedule(2000, date(2026, 5, 1), date(2026, 6, 1), 25, 45)
		self.assertEqual((late["deposit"], late["balance"]), (2000, 0))

	def test_cancellation(self):
		rules = [
			{"days_before": 60, "charge_pct": 10},
			{"days_before": 30, "charge_pct": 50},
			{"days_before": 0, "charge_pct": 100},
		]
		self.assertEqual(
			pricing.cancellation(2000, 500, 90, rules),
			{"charge_pct": 10, "charge": 200, "refund": 300, "still_owed": 0},
		)
		self.assertEqual(pricing.cancellation(2000, 500, 45, rules)["still_owed"], 500)
		self.assertEqual(pricing.cancellation(2000, 2000, 10, rules)["refund"], 0)
		self.assertEqual(pricing.cancellation(2000, 0, -1, rules)["charge_pct"], 100)

	def test_payment_state(self):
		today = date(2026, 3, 1)
		self.assertEqual(pricing.payment_state(1000, 1000, 250, date(2026, 4, 1), today), "Paid")
		self.assertEqual(pricing.payment_state(1000, 100, 250, date(2026, 4, 1), today), "Due")
		self.assertEqual(pricing.payment_state(1000, 250, 250, date(2026, 4, 1), today), "Deposit Paid")
		self.assertEqual(pricing.payment_state(1000, 250, 250, date(2026, 2, 1), today), "Overdue")


class TestInventory(unittest.TestCase):
	def test_seats_and_status(self):
		now = datetime(2026, 3, 1, 12)
		books = [
			{"status": "Confirmed", "pax": 4},
			{"status": "On Hold", "pax": 2, "hold_until": datetime(2026, 3, 1, 10)},
			{"status": "On Hold", "pax": 3, "hold_until": datetime(2026, 3, 2)},
			{"status": "Cancelled", "pax": 5},
			{"status": "Quotation", "pax": 9},
		]
		self.assertEqual(inventory.seats_taken(books, now), 7)
		self.assertEqual(inventory.seats_taken(books), 9)
		d, t = date(2026, 4, 1), date(2026, 3, 1)
		self.assertEqual(inventory.status(20, 7, 10, d, t), "Open")
		self.assertEqual(inventory.status(20, 12, 10, d, t), "Guaranteed")
		self.assertEqual(inventory.status(20, 20, 10, d, t), "Full")
		self.assertEqual(inventory.status(20, 5, 10, d, d), "Departed")
		self.assertEqual(inventory.status(20, 5, 10, d, t, "Cancelled"), "Cancelled")
		self.assertTrue(inventory.can_book(20, 18, 2))
		self.assertFalse(inventory.can_book(20, 18, 3))
		self.assertTrue(inventory.can_book(20, 18, 3, overbook=1))
		self.assertTrue(inventory.early_bird_open(date(2026, 3, 1), t))
		self.assertFalse(inventory.early_bird_open(None, t))


class TestTravel(unittest.TestCase):
	def test_rooms(self):
		r = pricing.rooms(
			[
				{"room": "Twin"},
				{"room": "Twin"},
				{"room": "Twin"},
				{"room": "Single"},
				{"type": "Infant"},
				{"type": "Child", "room": "No Bed"},
				{"room": "Triple"},
			]
		)
		self.assertEqual(
			(r["Single"], r["Twin"], r["Triple"], r["unmatched_twin"], r["unmatched_triple"]), (1, 2, 1, 1, 2)
		)

	def test_people(self):
		self.assertEqual(travel.age_on(date(2016, 6, 15), date(2026, 6, 14)), 9)
		self.assertEqual(travel.age_on(date(2016, 6, 15), date(2026, 6, 15)), 10)
		self.assertEqual(travel.traveller_type(date(2025, 1, 1), date(2026, 6, 1)), "Infant")
		self.assertEqual(travel.traveller_type(date(2020, 1, 1), date(2026, 6, 1)), "Child")
		self.assertEqual(travel.traveller_type(date(1990, 1, 1), date(2026, 6, 1)), "Adult")
		self.assertEqual(travel.traveller_type(None, date(2026, 6, 1)), "Adult")
		self.assertEqual(travel.add_months(date(2026, 8, 31), 6), date(2027, 2, 28))
		self.assertTrue(travel.passport_ok(date(2027, 3, 1), date(2026, 9, 1)))
		self.assertFalse(travel.passport_ok(date(2027, 2, 28), date(2026, 9, 1)))
		self.assertFalse(travel.passport_ok(None, date(2026, 9, 1)))
		self.assertEqual(travel.day_dates(date(2026, 12, 30), 3)[-1], date(2027, 1, 1))
		self.assertEqual(travel.return_date(date(2026, 12, 30), 4), date(2027, 1, 3))


if __name__ == "__main__":
	unittest.main()

"""Demo data: destinations, suppliers, agents, a promo code, three packages with itineraries, costs and seasons,
past departures that travelled and future ones on sale, enquiries, and bookings made through the real code on
the days they would have been made (quotations, holds, deposits, full payments, an overdue balance and a
cancellation with a charge). No emails are sent."""

import random
from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import add_days, getdate, nowdate

from tour_desk.utils import bookings, catalogue
from tour_desk.utils.settings import clear_cache

DESTINATIONS = [
	("Swiss Alps", "Switzerland", "Mountains, lakes and rack railways."),
	("Kyoto", "Japan", "Temples, gardens and tea houses."),
	("Marrakech", "Morocco", "Souks, riads and the Atlas mountains."),
]
SUPPLIERS = [
	("Alpenhof Hotels", "Hotel", "Swiss Alps"),
	("Glacier Coaches", "Transport", "Swiss Alps"),
	("Gion Ryokan Group", "Hotel", "Kyoto"),
	("Kansai Guides", "Guide", "Kyoto"),
	("Riad Collection", "Hotel", "Marrakech"),
	("Atlas Overland", "Transport", "Marrakech"),
]
PACKAGES = [
	{
		"code": "ALP-7",
		"package_name": "Swiss Alps by Rail",
		"destination": "Swiss Alps",
		"category": "Adventure",
		"nights": 6,
		"price_twin": 2450,
		"single_supplement": 520,
		"triple_reduction": 90,
		"child_price": 1650,
		"child_no_bed_price": 1100,
		"infant_price": 150,
		"min_pax": 8,
		"max_pax": 18,
		"group_size": 6,
		"group_discount_pct": 5,
		"highlights": "Glacier Express panorama ride\nJungfraujoch, the top of Europe\nLake Lucerne cruise",
		"inclusions": "6 nights in 4-star hotels\nDaily breakfast and 3 dinners\nSwiss Travel Pass\nTour leader",
		"exclusions": "Flights\nTravel insurance\nLunches",
		"itinerary": [
			("Arrive in Zurich", "Breakfast", "Zurich"),
			("Lucerne and the lake", "Breakfast", "Lucerne"),
			("Mount Pilatus", "Half Board", "Lucerne"),
			("Interlaken", "Breakfast", "Interlaken"),
			("Jungfraujoch", "Half Board", "Interlaken"),
			("Glacier Express to Zermatt", "Half Board", "Zermatt"),
			("Depart from Zurich", "Breakfast", ""),
		],
		"components": [
			("Alpenhof Hotels", "Accommodation", "4-star hotel, twin room", "Per Room", 210, 6),
			("Glacier Coaches", "Transport", "Rail pass and transfers", "Per Person", 420, 0),
			("Glacier Coaches", "Guide", "Tour leader", "Per Group", 2400, 0),
		],
		"seasons": [(12, 18, 1, 5, 15, "Christmas")],
	},
	{
		"code": "KYO-5",
		"package_name": "Kyoto Temples and Tea",
		"destination": "Kyoto",
		"category": "Culture",
		"nights": 4,
		"price_twin": 1890,
		"single_supplement": 380,
		"triple_reduction": 0,
		"child_price": 1390,
		"child_no_bed_price": 990,
		"infant_price": 100,
		"min_pax": 6,
		"max_pax": 14,
		"group_size": 0,
		"group_discount_pct": 0,
		"highlights": "Fushimi Inari at dawn\nTea ceremony with a master\nArashiyama bamboo grove",
		"inclusions": "4 nights in a ryokan\nBreakfast and 2 kaiseki dinners\nLicensed guide",
		"exclusions": "Flights\nJapan visa if needed",
		"itinerary": [
			("Arrive in Kyoto", "", "Kyoto"),
			("Fushimi Inari and Gion", "Breakfast", "Kyoto"),
			("Arashiyama", "Full Board", "Kyoto"),
			("Nara day trip", "Breakfast", "Kyoto"),
			("Depart", "Breakfast", ""),
		],
		"components": [
			("Gion Ryokan Group", "Accommodation", "Ryokan, twin room", "Per Room", 260, 4),
			("Kansai Guides", "Guide", "Licensed guide", "Per Group", 1600, 0),
			("Kansai Guides", "Activity", "Tea ceremony", "Per Person", 60, 0),
		],
		"seasons": [(3, 25, 4, 10, 20, "Cherry blossom")],
	},
	{
		"code": "MAR-6",
		"package_name": "Marrakech and the Atlas",
		"destination": "Marrakech",
		"category": "Culture",
		"nights": 5,
		"price_twin": 1290,
		"single_supplement": 240,
		"triple_reduction": 60,
		"child_price": 890,
		"child_no_bed_price": 590,
		"infant_price": 80,
		"min_pax": 6,
		"max_pax": 16,
		"group_size": 8,
		"group_discount_pct": 7,
		"highlights": "Medina food walk\nA night in the Agafay desert\nAtlas mountain villages",
		"inclusions": "5 nights in riads and a desert camp\nDaily breakfast\nAll transfers",
		"exclusions": "Flights\nTips",
		"itinerary": [
			("Arrive in Marrakech", "", "Marrakech"),
			("The medina", "Breakfast", "Marrakech"),
			("Atlas villages", "Half Board", "Imlil"),
			("Agafay desert camp", "Full Board", "Agafay"),
			("Free day", "Breakfast", "Marrakech"),
			("Depart", "Breakfast", ""),
		],
		"components": [
			("Riad Collection", "Accommodation", "Riad, twin room", "Per Room", 120, 5),
			("Atlas Overland", "Transport", "4x4 and transfers", "Per Group", 1500, 0),
		],
		"seasons": [],
	},
]
NAMES = [
	"Olivia Grant",
	"Noah Fischer",
	"Mia Rossi",
	"Lucas Martin",
	"Sofia Haddad",
	"Ethan Brooks",
	"Amelia Kim",
	"Leo Novak",
	"Chloe Dubois",
	"Adam Shah",
	"Zara Ahmed",
	"Ivan Petrov",
	"Nora Lind",
	"Omar Farouk",
]


def load() -> str:
	if frappe.db.exists("TD Destination", "Swiss Alps"):
		return _("The demo data is already there.")
	rng = random.Random(25)
	frappe.db.set_single_value(
		"TourDesk Settings",
		{
			"email_confirmations": 0,
			"payment_instructions": "Bank transfer to TourDesk Travel Ltd, IBAN XX00 0000 0000 0000, quoting your booking number.",
		},
	)
	clear_cache()
	try:
		masters()
		count = 0
		count += season(rng, back=150, offsets=[-90, -60], past=True)
		count += season(rng, back=70, offsets=[20, 45, 80], past=False)
		enquiries()
	finally:
		frappe.flags.tour_desk_today = None
		frappe.db.set_single_value("TourDesk Settings", "email_confirmations", 1)
		clear_cache()
	catalogue.close_past()
	bookings.mark_travelled()
	for d in frappe.get_all("TD Departure", pluck="name"):
		dep = frappe.get_doc("TD Departure", d)
		if dep.status == "Departed":
			catalogue.build_costs(dep)
			dep.save(ignore_permissions=True)
		catalogue.refresh(d)
	return _(
		"Demo data created: three packages, {0} bookings with payments, enquiries and departures past and future."
	).format(count)


def masters():
	for name, country, desc in DESTINATIONS:
		frappe.get_doc(
			{
				"doctype": "TD Destination",
				"destination_name": name,
				"country": country if frappe.db.exists("Country", country) else None,
				"description": desc,
			}
		).insert(ignore_permissions=True)
	for name, kind, dest in SUPPLIERS:
		frappe.get_doc(
			{
				"doctype": "TD Supplier",
				"supplier_name": name,
				"supplier_type": kind,
				"destination": dest,
				"email": f"reservations@{name.lower().replace(' ', '')}.example.com",
			}
		).insert(ignore_permissions=True)
	for name, pct in (("Wanderlust Partners", 10), ("City Travel Shop", 8)):
		frappe.get_doc(
			{
				"doctype": "TD Agent",
				"agent_name": name,
				"commission_pct": pct,
				"email": f"desk@{name.lower().replace(' ', '')}.example.com",
			}
		).insert(ignore_permissions=True)
	frappe.get_doc(
		{
			"doctype": "TD Promo Code",
			"code": "SPRING10",
			"kind": "Percent",
			"value": 10,
			"min_pax": 2,
			"max_uses": 50,
		}
	).insert(ignore_permissions=True)
	year = getdate(nowdate()).year
	for p in PACKAGES:
		doc = frappe.get_doc(
			{
				"doctype": "TD Package",
				**{k: v for k, v in p.items() if k not in ("itinerary", "components", "seasons")},
				"published": 1,
				"itinerary": [
					{"day": i, "title": t, "meals": m, "overnight": o}
					for i, (t, m, o) in enumerate(p["itinerary"], 1)
				],
				"components": [
					{
						"supplier": s,
						"component_type": c,
						"description": d,
						"cost_basis": b,
						"unit_cost": u,
						"nights": n,
					}
					for s, c, d, b, u, n in p["components"]
				],
				"seasons": [
					{
						"from_date": f"{y}-{fm:02d}-{fd:02d}",
						"to_date": f"{y + (1 if tm < fm else 0)}-{tm:02d}-{td:02d}",
						"pct": pct,
						"label": label,
					}
					for (fm, fd, tm, td, pct, label) in p["seasons"]
					for y in (year - 1, year, year + 1)
				],
			}
		)
		doc.insert(ignore_permissions=True)


def party(rng) -> list[dict]:
	"""A realistic party: a couple, a family, friends or a solo traveller."""
	kind = rng.choice(["couple", "couple", "family", "solo", "friends"])
	names = rng.sample(NAMES, 4)
	if kind == "solo":
		return [{"full_name": names[0], "traveller_type": "Adult", "room": "Single"}]
	if kind == "family":
		return [
			{"full_name": names[0], "traveller_type": "Adult", "room": "Twin"},
			{"full_name": names[1], "traveller_type": "Adult", "room": "Twin"},
			{
				"full_name": f"{names[2].split()[0]} {names[0].split()[1]}",
				"traveller_type": "Child",
				"room": "No Bed",
			},
		]
	if kind == "friends":
		return [{"full_name": n, "traveller_type": "Adult", "room": "Triple"} for n in names[:3]]
	return [{"full_name": n, "traveller_type": "Adult", "room": "Twin"} for n in names[:2]]


def on_day(day):
	frappe.flags.tour_desk_today = getdate(day)


def backdate(doctype, name, day):
	frappe.db.sql(
		f"update `tab{doctype}` set creation = %s, modified = %s where name = %s",
		(f"{day} 10:00:00", f"{day} 10:00:00", name),
	)


def pay(booking, amount, kind, day):
	p = frappe.get_doc(
		{
			"doctype": "TD Payment",
			"booking": booking,
			"payment_type": kind,
			"amount": amount,
			"payment_date": day,
			"mode": "Bank Transfer",
		}
	)
	p.insert(ignore_permissions=True)
	p.submit()


def season(rng, back: int, offsets: list[int], past: bool) -> int:
	"""Open departures `offsets` days from today, then sell them as if from `back` days ago onwards."""
	start = getdate(add_days(nowdate(), -back))
	on_day(start)
	deps = []
	for p in PACKAGES:
		for off in offsets:
			day = add_days(nowdate(), off)
			d = frappe.get_doc(
				{
					"doctype": "TD Departure",
					"package": p["code"],
					"departure_date": day,
					"early_bird_deadline": add_days(start, 20),
					"early_bird_pct": 5,
					"tour_leader": rng.choice(["Max Weber", "Yuki Sato", "Sara Benali"]),
				}
			)
			d.insert(ignore_permissions=True)
			backdate("TD Departure", d.name, start)
			deps.append(d)
	count = 0
	for d in deps:
		for _i in range(rng.randint(3, 6)):
			latest = min(getdate(d.departure_date) - timedelta(days=10), getdate(nowdate()))
			booked = add_days(start, rng.randint(0, max((latest - start).days, 0)))
			on_day(booked)
			rows = party(rng)
			agent = rng.choice([None, None, None, "Wanderlust Partners", "City Travel Shop"])
			doc = frappe.get_doc(
				{
					"doctype": "TD Booking",
					"departure": d.name,
					"customer_name": rows[0]["full_name"],
					"email": f"{rows[0]['full_name'].lower().replace(' ', '.')}@example.com",
					"phone": f"+44 7700 9{rng.randint(10000, 99999)}",
					"source": "Agent" if agent else rng.choice(["Desk", "Website"]),
					"agent": agent,
					"promo_code": "SPRING10"
					if (not agent and rng.random() < 0.15 and len(rows) >= 2)
					else None,
					"travellers": [
						dict(
							r,
							passport_number=f"P{rng.randint(1000000, 9999999)}",
							passport_expiry=add_days(nowdate(), rng.choice([120, 900, 1800, 2400])),
						)
						for r in rows
					],
				}
			)
			doc.insert(ignore_permissions=True)
			backdate("TD Booking", doc.name, booked)
			doc.reload()
			count += 1
			roll = rng.random()
			if not past and roll < 0.12:
				continue  # a quotation still being considered
			if not past and roll < 0.22:
				on_day(nowdate())
				bookings.hold(doc)
				continue
			bookings.confirm(doc)
			doc.reload()
			pay(
				doc.name, doc.deposit_amount, "Deposit", min(getdate(add_days(booked, 2)), getdate(nowdate()))
			)
			doc.reload()
			if doc.outstanding and (past or rng.random() < 0.55):
				pay_day = getdate(doc.balance_due) if doc.balance_due else add_days(booked, 3)
				on_day(min(pay_day, getdate(nowdate())))
				pay(doc.name, doc.outstanding, "Balance", min(pay_day, getdate(nowdate())))
			if not past and roll > 0.93:
				on_day(add_days(nowdate(), -3))
				bookings.cancel(frappe.get_doc("TD Booking", doc.name), _("Change of plans"))
	on_day(nowdate())
	return count


def enquiries():
	day = getdate(nowdate())
	for i, (name, source, status, pkg) in enumerate(
		[
			("Hannah Cole", "Website", "New", "ALP-7"),
			("Ravi Menon", "Phone", "Contacted", "KYO-5"),
			("Julia Weiss", "Email", "Quoted", "MAR-6"),
			("Tom Baker", "Social", "Lost", "ALP-7"),
			("Aiko Tanaka", "Agent", "New", None),
		]
	):
		e = frappe.get_doc(
			{
				"doctype": "TD Enquiry",
				"full_name": name,
				"email": f"{name.lower().replace(' ', '.')}@example.com",
				"source": source,
				"status": status,
				"package": pkg,
				"travel_month": (day + timedelta(days=60 + 15 * i)).strftime("%B %Y"),
				"adults": 2,
				"children": 1 if i == 2 else 0,
				"follow_up_on": add_days(day, i + 1),
				"lost_reason": "Chose a cheaper operator" if status == "Lost" else None,
			}
		)
		e.insert(ignore_permissions=True)

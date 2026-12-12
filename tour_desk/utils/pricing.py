"""Tour prices with no Frappe imports: per-traveller fares by room, seasons, early-bird, group and promo
discounts, add-ons, deposits and the balance date, and cancellation charges."""

from datetime import date, timedelta
from math import ceil

ADULT_ROOMS = ("Twin", "Single", "Triple")


def fare(traveller_type: str, room: str, prices: dict) -> float:
	"""prices: {"twin" (per person sharing), "single_supplement", "triple_reduction", "child", "child_no_bed", "infant"}."""
	if traveller_type == "Infant":
		return float(prices.get("infant") or 0)
	if traveller_type == "Child":
		return float(
			prices.get("child_no_bed")
			if room == "No Bed" and prices.get("child_no_bed") is not None
			else prices.get("child") or 0
		)
	base = float(prices.get("twin") or 0)
	if room == "Single":
		return base + float(prices.get("single_supplement") or 0)
	if room == "Triple":
		return base - float(prices.get("triple_reduction") or 0)
	return base


def season_pct(departure: date, seasons: list[dict]) -> float:
	"""The surcharge (or, if negative, reduction) of the first season [{"from_date", "to_date", "pct"}] the date falls in."""
	for s in seasons:
		if s["from_date"] <= departure <= s["to_date"]:
			return float(s["pct"] or 0)
	return 0.0


def paying(travellers: list[dict]) -> int:
	"""Infants travel on a lap: they do not count for seats or group sizes."""
	return sum(1 for t in travellers if t.get("type") != "Infant")


def promo_discount(subtotal: float, promo: dict | None, pax: int) -> float:
	if not promo:
		return 0.0
	if pax < int(promo.get("min_pax") or 0):
		return 0.0
	if promo.get("kind") == "Amount":
		return round(min(float(promo.get("value") or 0), subtotal), 2)
	return round(subtotal * float(promo.get("value") or 0) / 100, 2)


def price(
	travellers: list[dict],
	prices: dict,
	adjust_pct: float = 0,
	early_pct: float = 0,
	group: dict | None = None,
	promo: dict | None = None,
	addons: list[dict] | None = None,
	commission_pct: float = 0,
) -> dict:
	"""travellers: [{"type": Adult/Child/Infant, "room": Twin/Single/Triple/No Bed}].
	adjust_pct: season and departure adjustments together. group: {"size", "pct"}."""
	fares = []
	for t in travellers:
		f = fare(t.get("type") or "Adult", t.get("room") or "Twin", prices)
		fares.append(round(f * (1 + adjust_pct / 100), 2))
	subtotal = round(sum(fares), 2)
	pax = paying(travellers)
	early = round(subtotal * early_pct / 100, 2) if early_pct else 0.0
	group_disc = 0.0
	if group and group.get("size") and pax >= int(group["size"]):
		group_disc = round(subtotal * float(group.get("pct") or 0) / 100, 2)
	after = subtotal - early - group_disc
	promo_disc = promo_discount(after, promo, pax)
	extras = round(sum(float(a.get("qty") or 1) * float(a.get("rate") or 0) for a in addons or []), 2)
	total = round(after - promo_disc + extras, 2)
	return {
		"fares": fares,
		"subtotal": subtotal,
		"early_bird": early,
		"group_discount": group_disc,
		"promo_discount": promo_disc,
		"addons": extras,
		"total": total,
		"commission": round((total - extras) * commission_pct / 100, 2),
		"pax": pax,
	}


def schedule(total: float, booked: date, departure: date, deposit_pct: float, balance_days: int) -> dict:
	"""Deposit now and the balance a number of days before departure; inside that window, everything now."""
	balance_due = departure - timedelta(days=balance_days)
	if balance_due <= booked:
		return {"deposit": round(total, 2), "deposit_due": booked, "balance": 0.0, "balance_due": booked}
	deposit = round(total * deposit_pct / 100, 2)
	return {
		"deposit": deposit,
		"deposit_due": booked,
		"balance": round(total - deposit, 2),
		"balance_due": balance_due,
	}


def cancellation(total: float, paid: float, days_before: int, rules: list[dict]) -> dict:
	"""rules: [{"days_before", "charge_pct"}]: cancelled at least `days_before` days ahead costs `charge_pct`.
	The rule with the most days that still applies wins; closer than every rule costs everything."""
	pct = 100.0
	for r in sorted(rules, key=lambda r: -int(r["days_before"])):
		if days_before >= int(r["days_before"]):
			pct = float(r["charge_pct"])
			break
	charge = round(total * pct / 100, 2)
	return {
		"charge_pct": pct,
		"charge": charge,
		"refund": round(max(paid - charge, 0), 2),
		"still_owed": round(max(charge - paid, 0), 2),
	}


def payment_state(total: float, paid: float, deposit: float, balance_due: date | None, today: date) -> str:
	if total and paid >= total - 0.005:
		return "Paid"
	if paid + 0.005 < deposit:
		return "Due"
	if balance_due and today > balance_due:
		return "Overdue"
	return "Due" if balance_due and today == balance_due else "Deposit Paid"


def rooms(travellers: list[dict]) -> dict:
	"""Rooms a party needs; an odd traveller in twin rooms is reported as unmatched (shares or pays single)."""
	count = {
		r: sum(1 for t in travellers if t.get("type") != "Infant" and (t.get("room") or "Twin") == r)
		for r in ADULT_ROOMS
	}
	return {
		"Single": count["Single"],
		"Twin": ceil(count["Twin"] / 2),
		"Triple": ceil(count["Triple"] / 3),
		"unmatched_twin": count["Twin"] % 2,
		"unmatched_triple": (3 - count["Triple"] % 3) % 3,
	}

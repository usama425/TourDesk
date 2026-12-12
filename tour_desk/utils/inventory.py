"""Seats and departure status with no Frappe imports."""

from datetime import date, datetime

HOLDS_SEATS = ("On Hold", "Confirmed", "Fully Paid", "Travelled")


def seats_taken(bookings: list[dict], now: datetime | None = None) -> int:
	"""Seats held by bookings [{"status", "pax", "hold_until"}]; holds past their time no longer count."""
	taken = 0
	for b in bookings:
		if b["status"] not in HOLDS_SEATS:
			continue
		if b["status"] == "On Hold" and now and b.get("hold_until") and b["hold_until"] < now:
			continue
		taken += int(b.get("pax") or 0)
	return taken


def status(
	capacity: int, booked: int, min_pax: int, departure: date, today: date, current: str = "Open"
) -> str:
	if current in ("Cancelled", "Closed"):
		return current
	if today >= departure:
		return "Departed"
	if capacity and booked >= capacity:
		return "Full"
	if min_pax and booked >= min_pax:
		return "Guaranteed"
	return "Open"


def can_book(capacity: int, booked: int, pax: int, overbook: int = 0) -> bool:
	return booked + pax <= capacity + overbook


def early_bird_open(deadline: date | None, booked_on: date) -> bool:
	return bool(deadline) and booked_on <= deadline

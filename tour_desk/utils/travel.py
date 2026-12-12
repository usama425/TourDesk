"""Travellers and itineraries with no Frappe imports: ages, traveller types, passport validity and day dates."""

from calendar import monthrange
from datetime import date, timedelta


def age_on(dob: date, day: date) -> int:
	return day.year - dob.year - ((day.month, day.day) < (dob.month, dob.day))


def traveller_type(dob: date | None, on: date, child_age: int = 12, infant_age: int = 2) -> str:
	if not dob:
		return "Adult"
	age = age_on(dob, on)
	if age < infant_age:
		return "Infant"
	if age < child_age:
		return "Child"
	return "Adult"


def add_months(day: date, months: int) -> date:
	month = day.month - 1 + months
	year = day.year + month // 12
	month = month % 12 + 1
	return date(year, month, min(day.day, monthrange(year, month)[1]))


def passport_ok(expiry: date | None, return_date: date, months: int = 6) -> bool:
	"""Many countries want a passport valid for some months after the trip ends."""
	return bool(expiry) and expiry >= add_months(return_date, months)


def day_dates(departure: date, days: int) -> list[date]:
	return [departure + timedelta(days=i) for i in range(max(days, 1))]


def return_date(departure: date, nights: int) -> date:
	return departure + timedelta(days=nights)

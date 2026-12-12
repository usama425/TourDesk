"""Data for print formats (exposed through the jinja hook)."""

import frappe


def td_rooming(departure: str) -> list[dict]:
	"""Confirmed travellers of a departure, grouped by booking and room."""
	return frappe.db.sql(
		"""select b.name as booking, b.customer_name, b.phone, t.full_name, t.traveller_type, t.room,
			t.date_of_birth, t.passport_number, t.passport_expiry, t.passport_ok
		from `tabTD Booking Traveller` t join `tabTD Booking` b on b.name = t.parent and t.parenttype = 'TD Booking'
		where b.departure = %s and b.status in ('Confirmed', 'Fully Paid', 'Travelled')
		order by b.name, t.idx""",
		departure,
		as_dict=True,
	)


def td_package(package: str):
	"""The package with its itinerary, inclusions and exclusions as lists."""
	doc = frappe.get_cached_doc("TD Package", package)
	return frappe._dict(
		name=doc.name,
		package_name=doc.package_name,
		destination=doc.destination,
		nights=doc.nights,
		days=doc.days,
		itinerary=doc.itinerary,
		inclusions=[x.strip() for x in (doc.inclusions or "").splitlines() if x.strip()],
		exclusions=[x.strip() for x in (doc.exclusions or "").splitlines() if x.strip()],
	)

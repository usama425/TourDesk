"""Scheduled jobs."""

import frappe

from tour_desk.utils import bookings, catalogue


def hourly():
	"""Seat holds that ran out go back to being quotations."""
	bookings.expire_holds()


def daily():
	"""Departures that left, trips that ended, balance reminders and departures not yet guaranteed."""
	bookings.expire_holds()
	catalogue.close_past()
	bookings.mark_travelled()
	bookings.reminders()
	low_alerts()
	frappe.db.commit()


def low_alerts():
	from frappe import _

	from tour_desk.utils import notify
	from tour_desk.utils.roles import MANAGER, OPS

	for d in catalogue.low_departures():
		subject = _("Departure {0} has {1} of {2} travellers needed").format(
			d.name, d.seats_booked or 0, d.min_pax or 0
		)
		if not frappe.db.exists("Notification Log", {"subject": subject}):
			notify.alert(notify.users_with(MANAGER, OPS), subject, "TD Departure", d.name)

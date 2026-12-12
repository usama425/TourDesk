"""Emails and bell notifications sent by TourDesk."""

import frappe
from frappe import _
from frappe.utils import cint, get_url

from tour_desk.utils.roles import MANAGER, SALES
from tour_desk.utils.settings import brand_name, setting, today


def users_with(*roles) -> list[str]:
	users = frappe.get_all(
		"Has Role", filters={"role": ["in", roles], "parenttype": "User"}, pluck="parent", distinct=True
	)
	return [
		u for u in users if u not in ("Administrator", "Guest") and frappe.db.get_value("User", u, "enabled")
	]


def alert(users, subject: str, doctype: str, name: str) -> None:
	for user in dict.fromkeys(u for u in users if u):
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"subject": subject,
				"for_user": user,
				"type": "Alert",
				"document_type": doctype,
				"document_name": name,
			}
		).insert(ignore_permissions=True)


def send(recipients, subject: str, template: str, args: dict, reference=None) -> bool:
	recipients = [r for r in dict.fromkeys(recipients or []) if r]
	if not recipients or not cint(setting("email_confirmations", 1)):
		return False
	frappe.sendmail(
		recipients=recipients,
		subject=subject,
		template=template,
		args=dict(args, brand=brand_name()),
		reference_doctype=reference[0] if reference else None,
		reference_name=reference[1] if reference else None,
	)
	return True


def trip_link(doc) -> str | None:
	"""A fresh manage-my-trip link (each email issues a new one, the old ones stop working)."""
	from tour_desk.utils.bookings import issue_token

	return get_url(f"/my-trip/{issue_token(doc)}")


def booking_email(doc, heading: str, intro: str, link: str | None = None) -> bool:
	return send(
		[doc.email],
		f"{heading}: {doc.name}",
		"tour_desk_booking",
		{
			"doc": doc,
			"heading": heading,
			"intro": intro,
			"link": link,
			"package_name": frappe.get_cached_value("TD Package", doc.package, "package_name"),
			"instructions": setting("payment_instructions") if doc.outstanding else None,
		},
		reference=(doc.doctype, doc.name),
	)


def booking_received(doc, link: str) -> bool:
	until = frappe.format_value(doc.hold_until, {"fieldtype": "Datetime"}) if doc.hold_until else ""
	sent = booking_email(
		doc,
		_("We are holding your seats"),
		_("Your seats are held until {0}. Pay the deposit to confirm the booking.").format(until),
		link,
	)
	alert(
		users_with(MANAGER, SALES),
		_("Online booking {0} from {1}").format(doc.name, doc.customer_name),
		doc.doctype,
		doc.name,
	)
	return sent


def confirmation(doc) -> bool:
	if not doc.email:
		return False
	return booking_email(
		doc,
		_("Your booking is confirmed"),
		_("Thank you for booking with us. You can add traveller details and see your trip at any time."),
		trip_link(doc),
	)


def payment_received(payment, booking) -> bool:
	if not booking.email:
		return False
	return send(
		[booking.email],
		_("Payment received: {0}").format(booking.name),
		"tour_desk_payment",
		{"doc": payment, "booking": booking},
		reference=(booking.doctype, booking.name),
	)


def balance_reminder(doc) -> bool:
	if doc.reminder_sent_on:
		return False
	sent = booking_email(
		doc,
		_("Your balance is due soon"),
		_("A friendly reminder that the balance for your trip falls due soon."),
		trip_link(doc),
	)
	if sent:
		doc.db_set("reminder_sent_on", today(), update_modified=False)
	return sent


def cancellation_request(doc, reason: str) -> None:
	doc.add_comment("Comment", _("The customer asked to cancel: {0}").format(reason or "-"))
	alert(
		[*users_with(MANAGER, SALES), doc.sales_person],
		_("{0} asked to cancel booking {1}").format(doc.customer_name, doc.name),
		doc.doctype,
		doc.name,
	)

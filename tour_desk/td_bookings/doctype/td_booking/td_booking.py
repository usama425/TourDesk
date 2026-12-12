# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from tour_desk.utils import bookings
from tour_desk.utils.roles import require_sales


class TDBooking(Document):
	def validate(self):
		bookings.validate(self)

	def on_update(self):
		bookings.after_save(self)

	def on_trash(self):
		if self.status not in ("Quotation", "Cancelled") or frappe.db.exists(
			"TD Payment", {"booking": self.name, "docstatus": 1}
		):
			frappe.throw(_("Only quotations without payments can be deleted; cancel the booking instead."))

	def after_delete(self):
		from tour_desk.utils import catalogue

		catalogue.refresh(self.departure)

	@frappe.whitelist()
	def hold(self):
		require_sales()
		bookings.hold(self)

	@frappe.whitelist()
	def confirm(self):
		require_sales()
		bookings.confirm(self)

	@frappe.whitelist()
	def cancel_booking(self, reason: str | None = None, waive: int = 0):
		require_sales()
		if int(waive):
			from tour_desk.utils.roles import require_manager

			require_manager()
		return bookings.cancel(self, reason, bool(int(waive)))

	@frappe.whitelist()
	def preview_cancellation(self):
		from frappe.utils import flt, getdate

		from tour_desk.utils import pricing
		from tour_desk.utils.settings import setting, today

		policy = frappe.get_cached_value("TD Package", self.package, "cancellation_policy") or setting(
			"default_policy"
		)
		rules = (
			frappe.get_all(
				"TD Cancellation Rule",
				filters={"parent": policy, "parenttype": "TD Cancellation Policy"},
				fields=["days_before", "charge_pct"],
			)
			if policy
			else []
		)
		days = (getdate(self.departure_date) - today()).days
		out = pricing.cancellation(
			flt(self.total), bookings.paid(self.name), days, rules or [{"days_before": 0, "charge_pct": 100}]
		)
		out.update({"days_before": days, "policy": policy})
		return out

	@frappe.whitelist()
	def send_trip_link(self):
		require_sales()
		from tour_desk.utils import notify

		if not self.email:
			frappe.throw(_("Add the customer email first."))
		notify.booking_email(
			self,
			_("Your trip"),
			_("Here is the link to see your trip and add traveller details."),
			notify.trip_link(self),
		)
		frappe.msgprint(_("Sent to {0}.").format(self.email), alert=True)

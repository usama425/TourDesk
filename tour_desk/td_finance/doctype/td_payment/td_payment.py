# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from tour_desk.utils import bookings


class TDPayment(Document):
	def validate(self):
		bookings.validate_payment(self)

	def on_submit(self):
		bookings.after_payment(self)

	def on_cancel(self):
		bookings.after_payment(self)

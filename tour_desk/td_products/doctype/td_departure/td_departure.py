# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from tour_desk.utils import catalogue
from tour_desk.utils.roles import require_ops


class TDDeparture(Document):
	def validate(self):
		catalogue.validate_departure(self)

	def on_trash(self):
		if frappe.db.exists("TD Booking", {"departure": self.name}):
			frappe.throw(_("This departure has bookings; cancel it instead."))

	@frappe.whitelist()
	def build_costs(self):
		require_ops()
		catalogue.build_costs(self)
		self.save()

	@frappe.whitelist()
	def close_sales(self):
		require_ops()
		self.db_set("status", "Closed")

	@frappe.whitelist()
	def reopen(self):
		require_ops()
		self.db_set("status", "Open")
		catalogue.refresh(self.name)

	@frappe.whitelist()
	def cancel_departure(self, reason: str):
		require_ops()
		return catalogue.cancel_departure(self, reason)

	@frappe.whitelist()
	def rooming_list(self):
		return frappe.db.sql(
			"""select b.name as booking, b.customer_name, t.full_name, t.traveller_type, t.room, t.passport_number,
				t.passport_expiry, t.passport_ok
			from `tabTD Booking Traveller` t join `tabTD Booking` b on b.name = t.parent and t.parenttype = %s
			where b.departure = %s and b.status in ('Confirmed', 'Fully Paid', 'Travelled')
			order by t.room, b.name, t.idx""",
			("TD Booking", self.name),
			as_dict=True,
		)

# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class TDEnquiry(Document):
	def validate(self):
		if not self.assigned_to and self.is_new() and frappe.session.user not in ("Guest", "Administrator"):
			self.assigned_to = frappe.session.user
		if self.status == "Lost" and not self.lost_reason:
			frappe.throw(_("Say why the enquiry was lost."))

	@frappe.whitelist()
	def make_booking(self, departure: str):
		"""A quotation for a departure with placeholder travellers for the party size."""
		from tour_desk.utils.roles import require_sales

		require_sales()
		rows = [
			{
				"full_name": self.full_name if i == 0 else _("Adult {0}").format(i + 1),
				"traveller_type": "Adult",
				"room": "Twin",
			}
			for i in range(max(cint(self.adults), 1))
		]
		rows += [
			{"full_name": _("Child {0}").format(i + 1), "traveller_type": "Child", "room": "Twin"}
			for i in range(cint(self.children))
		]
		b = frappe.get_doc(
			{
				"doctype": "TD Booking",
				"departure": departure,
				"customer_name": self.full_name,
				"email": self.email,
				"phone": self.phone,
				"source": "Enquiry",
				"enquiry": self.name,
				"sales_person": self.assigned_to,
				"travellers": rows,
			}
		).insert()
		self.db_set({"booking": b.name, "status": "Quoted"})
		return b.name

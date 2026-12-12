# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class TDTraveller(Document):
	def validate(self):
		if self.passport_number:
			self.passport_number = self.passport_number.replace(" ", "").upper()
			other = frappe.db.get_value(
				"TD Traveller",
				{"passport_number": self.passport_number, "name": ["!=", self.name]},
				"full_name",
			)
			if other:
				frappe.throw(_("Passport {0} already belongs to {1}.").format(self.passport_number, other))

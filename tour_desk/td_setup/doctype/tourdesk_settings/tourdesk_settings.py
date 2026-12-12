# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt

from tour_desk.utils.settings import clear_cache


class TourDeskSettings(Document):
	def validate(self):
		if not 0 <= flt(self.default_deposit_pct) <= 100:
			frappe.throw(_("The deposit must be between 0 and 100%."))
		if cint(self.infant_age) >= cint(self.child_age):
			frappe.throw(_("Infants must be younger than children."))

	def on_update(self):
		clear_cache()

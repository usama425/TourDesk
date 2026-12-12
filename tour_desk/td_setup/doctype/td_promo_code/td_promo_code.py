# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate


class TDPromoCode(Document):
	def validate(self):
		self.code = (self.code or "").strip().upper()
		if flt(self.value) <= 0 or (self.kind == "Percent" and flt(self.value) > 100):
			frappe.throw(_("Give a discount between 0 and 100%, or an amount."))
		if self.valid_from and self.valid_to and getdate(self.valid_from) > getdate(self.valid_to):
			frappe.throw(_("The code ends before it starts."))

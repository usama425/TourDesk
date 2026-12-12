# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt


class TDCancellationPolicy(Document):
	def validate(self):
		days = [cint(r.days_before) for r in self.rules]
		if len(days) != len(set(days)):
			frappe.throw(_("Each number of days can appear only once."))
		self.rules.sort(key=lambda r: -cint(r.days_before))
		last = -1.0
		for i, r in enumerate(self.rules, 1):
			r.idx = i
			if not 0 <= flt(r.charge_pct) <= 100:
				frappe.throw(_("Row {0}: the charge must be between 0 and 100%.").format(i))
			if flt(r.charge_pct) < last:
				frappe.throw(_("Charges must not go down closer to departure (row {0}).").format(i))
			last = flt(r.charge_pct)

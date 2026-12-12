# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from tour_desk.utils import catalogue


class TDPackage(Document):
	def validate(self):
		catalogue.validate_package(self)

	@frappe.whitelist()
	def schedule_departures(self, start: str, every_days: int = 7, count: int = 4):
		"""Create departures at a fixed interval."""
		from frappe.utils import add_days, cint

		from tour_desk.utils.roles import require_ops

		require_ops()
		made = []
		for i in range(min(cint(count), 52)):
			day = add_days(start, i * cint(every_days))
			if frappe.db.exists(
				"TD Departure", {"package": self.name, "departure_date": day, "status": ["!=", "Cancelled"]}
			):
				continue
			made.append(
				frappe.get_doc({"doctype": "TD Departure", "package": self.name, "departure_date": day})
				.insert()
				.name
			)
		frappe.msgprint(_("{0} departures created.").format(len(made)), alert=True)
		return made

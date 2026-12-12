"""Optional ERPNext billing: a confirmed booking becomes a draft Sales Invoice for its customer."""

import frappe
from frappe import _
from frappe.utils import flt

from tour_desk.utils.settings import setting


def has_erpnext() -> bool:
	return "erpnext" in frappe.get_installed_apps()


def get_custom_fields() -> dict:
	return {
		"TourDesk Settings": [
			{
				"fieldname": "billing_section",
				"label": "Billing (ERPNext)",
				"fieldtype": "Section Break",
				"insert_after": "passport_months",
			},
			{
				"fieldname": "company",
				"label": "Company",
				"fieldtype": "Link",
				"options": "Company",
				"insert_after": "billing_section",
			},
			{
				"fieldname": "tour_item",
				"label": "Item for Tours",
				"fieldtype": "Link",
				"options": "Item",
				"insert_after": "company",
			},
		],
		"TD Booking": [
			{
				"fieldname": "customer",
				"label": "Customer",
				"fieldtype": "Link",
				"options": "Customer",
				"insert_after": "sales_person",
			},
			{
				"fieldname": "sales_invoice",
				"label": "Sales Invoice",
				"fieldtype": "Link",
				"options": "Sales Invoice",
				"insert_after": "outstanding",
				"read_only": 1,
				"no_copy": 1,
			},
		],
	}


def sync_custom_fields():
	if not has_erpnext():
		return
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	create_custom_fields(get_custom_fields(), ignore_validate=True, update=True)


def booking_invoice(doc) -> str | None:
	if not has_erpnext() or not doc.get("customer") or doc.get("sales_invoice") or not flt(doc.total):
		return None
	item, company = setting("tour_item"), setting("company")
	if not item or not company:
		doc.add_comment("Comment", _("Not invoiced: set the company and tour item in TourDesk Settings."))
		return None
	package_name = frappe.get_cached_value("TD Package", doc.package, "package_name")
	si = frappe.get_doc(
		{
			"doctype": "Sales Invoice",
			"customer": doc.customer,
			"company": company,
			"posting_date": frappe.utils.nowdate(),
			"due_date": doc.balance_due or frappe.utils.nowdate(),
			"items": [
				{
					"item_code": item,
					"qty": 1,
					"rate": flt(doc.total),
					"description": _("{0}, {1} to {2}, {3} travellers ({4})").format(
						package_name, doc.departure_date, doc.return_date, len(doc.travellers), doc.name
					),
				}
			],
		}
	)
	si.run_method("set_missing_values")
	for row in si.items:
		row.rate = flt(doc.total)
	si.run_method("calculate_taxes_and_totals")
	si.flags.ignore_permissions = True
	si.insert()
	frappe.db.set_value("TD Booking", doc.name, "sales_invoice", si.name, update_modified=False)
	return si.name

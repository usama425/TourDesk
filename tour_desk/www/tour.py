import frappe
from frappe import _
from frappe.utils import cint, getdate, nowdate

from tour_desk.utils.settings import brand_name, setting

no_cache = 1


def lines(text):
	return [x.strip() for x in (text or "").splitlines() if x.strip()]


def get_context(context):
	code = (frappe.form_dict.get("code") or "").strip().upper()[:60]
	package = frappe.db.get_value("TD Package", {"name": code, "published": 1}, "name")
	if not package:
		raise frappe.DoesNotExistError(_("Tour not found"))
	doc = frappe.get_doc("TD Package", package)
	context.doc = doc
	context.itinerary = doc.itinerary
	context.highlights, context.inclusions, context.exclusions = (
		lines(doc.highlights),
		lines(doc.inclusions),
		lines(doc.exclusions),
	)
	context.departures = frappe.get_all(
		"TD Departure",
		filters={
			"package": package,
			"status": ["in", ["Open", "Guaranteed", "Full"]],
			"departure_date": [">", getdate(nowdate())],
		},
		fields=[
			"name",
			"departure_date",
			"return_date",
			"status",
			"seats_available",
			"early_bird_deadline",
			"early_bird_pct",
		],
		order_by="departure_date asc",
		limit=24,
	)
	context.online = cint(setting("online_booking", 1))
	context.brand = brand_name()
	context.title = doc.package_name
	context.terms = setting("terms")
	context.no_breadcrumbs = 1
	return context

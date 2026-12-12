import frappe
from frappe import _

from tour_desk.utils import bookings
from tour_desk.utils.settings import brand_name, setting

no_cache = 1


def get_context(context):
	token = (frappe.form_dict.get("token") or "").strip()[:80]
	doc = bookings.by_token(token)
	context.brand = brand_name()
	context.title = _("My Trip")
	context.token = token
	context.no_breadcrumbs = 1
	context.doc = doc
	if not doc:
		return context
	package = frappe.get_cached_doc("TD Package", doc.package)
	context.package = package
	context.itinerary = package.itinerary
	context.editable = doc.status not in ("Cancelled", "Travelled")
	context.instructions = setting("payment_instructions") if doc.outstanding else None
	context.payments = frappe.get_all(
		"TD Payment",
		filters={"booking": doc.name, "docstatus": 1},
		fields=["payment_date", "payment_type", "amount"],
		order_by="payment_date asc",
	)
	return context

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from tour_desk.utils.settings import brand_name

no_cache = 1


def get_context(context):
	"""The tour catalogue: published packages with their next open departure."""
	destination = (frappe.form_dict.get("destination") or "").strip()[:140]
	category = (frappe.form_dict.get("category") or "").strip()[:60]
	filters = {"published": 1}
	if destination:
		filters["destination"] = destination
	if category:
		filters["category"] = category
	packages = frappe.get_all(
		"TD Package",
		filters=filters,
		fields=[
			"name",
			"package_name",
			"destination",
			"category",
			"nights",
			"days",
			"image",
			"price_twin",
			"currency",
			"highlights",
		],
		order_by="package_name asc",
	)
	for p in packages:
		nxt = frappe.get_all(
			"TD Departure",
			filters={
				"package": p.name,
				"status": ["in", ["Open", "Guaranteed"]],
				"departure_date": [">", getdate(nowdate())],
			},
			fields=["departure_date", "seats_available"],
			order_by="departure_date asc",
			limit=1,
		)
		p.next_departure = nxt[0].departure_date if nxt else None
		p.highlight_list = [h.strip() for h in (p.highlights or "").splitlines() if h.strip()][:3]
	context.packages = packages
	context.destinations = frappe.get_all(
		"TD Package", filters={"published": 1}, pluck="destination", distinct=True
	)
	context.categories = frappe.get_all(
		"TD Package", filters={"published": 1}, pluck="category", distinct=True
	)
	context.destination, context.category = destination, category
	context.brand = brand_name()
	context.title = _("Tours")
	return context

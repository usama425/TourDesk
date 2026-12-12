"""Install TourDesk: roles, a default cancellation policy and ERPNext fields when ERPNext is there."""

import frappe
from frappe import _

from tour_desk.utils import erpnext
from tour_desk.utils.roles import ROLES
from tour_desk.utils.settings import clear_cache

POLICY = "Standard"
RULES = [(60, 10), (30, 50), (14, 75), (0, 100)]  # cancelled at least N days before departure → charge %


def after_install():
	create_roles()
	create_policy()
	erpnext.sync_custom_fields()
	frappe.db.commit()
	print(_("TourDesk installed."))


def after_migrate():
	create_roles()
	erpnext.sync_custom_fields()


def before_uninstall():
	pass


def before_tests():
	frappe.clear_cache()
	after_install()


def create_roles():
	for role, desk_access in ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": desk_access}).insert(
				ignore_permissions=True
			)
	clear_cache()


def create_policy():
	if not frappe.db.exists("TD Cancellation Policy", POLICY):
		frappe.get_doc(
			{
				"doctype": "TD Cancellation Policy",
				"policy_name": POLICY,
				"rules": [{"days_before": d, "charge_pct": c} for d, c in RULES],
			}
		).insert(ignore_permissions=True)
	if not frappe.db.get_single_value("TourDesk Settings", "default_policy"):
		frappe.db.set_single_value("TourDesk Settings", "default_policy", POLICY)
	clear_cache()

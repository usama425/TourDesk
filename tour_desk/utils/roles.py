"""TourDesk roles and the checks every endpoint makes."""

import frappe
from frappe import _

MANAGER = "TD Manager"
SALES = "TD Sales"
OPS = "TD Operations"
ACCOUNTS = "TD Accounts"
STAFF = (MANAGER, SALES, OPS, ACCOUNTS)

# (role, desk access)
ROLES = [(MANAGER, 1), (SALES, 1), (OPS, 1), (ACCOUNTS, 1)]


def roles(user: str | None = None) -> set[str]:
	return set(frappe.get_roles(user or frappe.session.user))


def has_any(*wanted, user: str | None = None) -> bool:
	mine = roles(user)
	return "System Manager" in mine or bool(mine & set(wanted))


def require(*wanted) -> None:
	if not has_any(*wanted):
		frappe.throw(
			_("You need one of these roles: {0}.").format(", ".join(_(r) for r in wanted)),
			frappe.PermissionError,
		)


def require_sales() -> None:
	require(MANAGER, SALES)


def require_ops() -> None:
	require(MANAGER, OPS)


def require_accounts() -> None:
	require(MANAGER, ACCOUNTS)


def require_manager() -> None:
	require(MANAGER)


def has_app_permission() -> bool:
	return has_any(*STAFF)

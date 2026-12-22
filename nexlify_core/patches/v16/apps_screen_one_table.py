import frappe
from frappe.boot import get_app_data

SETTINGS = "Nexlify Apps Screen Settings"
DEPARTMENTS = "Nexlify Department Icon"
HIDDEN = "Nexlify Hidden App Icon"


def execute():
	"""One table of icons in place of Department Icons and Hidden App Icons, then the two old tables go."""
	if not frappe.db.table_exists(DEPARTMENTS):
		return
	fields = ["workspace", "label", "logo"]
	departments = frappe.get_all(DEPARTMENTS, filters={"parent": SETTINGS}, fields=fields, order_by="idx")
	settings = frappe.get_doc(SETTINGS)
	if departments and not settings.icons:
		hidden = frappe.get_all(HIDDEN, filters={"parent": SETTINGS}, pluck="app")
		settings.extend("icons", arrange(departments, hidden))
		settings.save()
	for doctype in (DEPARTMENTS, HIDDEN):
		frappe.delete_doc("DocType", doctype, force=True, ignore_missing=True)
		frappe.db.sql_ddl(f"drop table if exists `tab{doctype}`")


def arrange(departments, hidden):
	"""The screen's apps in their order, the departments in the place of the first hidden one, else after them."""
	apps = [app for app in get_app_data() if app["on_apps_screen"]]
	names = [app["app_name"] for app in sorted(apps, key=lambda app: app["sequence_id"])]
	place = next((i for i, name in enumerate(names) if name in hidden), len(names))
	before, after = ([{"app": name} for name in part if name not in hidden] for part in (names[:place], names[place:]))
	return [*before, *departments, *after]

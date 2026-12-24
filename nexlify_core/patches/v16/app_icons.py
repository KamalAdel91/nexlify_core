import frappe
from frappe.boot import get_app_data

TABLE = "Nexlify Apps Screen Icon"
SETTINGS = "Nexlify Apps Screen Settings"
OLD_FIELDS = ["app", "workspace", "label", "logo"]


def execute():
	"""Each row of the apps screen becomes a Nexlify App Icon in the same place; the apps that had no row are hidden.

	The rows' old columns go."""
	if not frappe.db.has_column(TABLE, "workspace"):
		return
	table = frappe.qb.DocType(TABLE)
	rows = frappe.qb.from_(table).select(*OLD_FIELDS).where(table.parent == SETTINGS).orderby(table.idx).run(as_dict=True)
	frappe.db.delete(TABLE, {"parent": SETTINGS})
	frappe.clear_document_cache(SETTINGS, SETTINGS)
	for row in rows:
		# each new icon adds itself at the end of the order
		frappe.get_doc(
			{
				"doctype": "Nexlify App Icon",
				"icon_name": icon_name(row),
				"logo": row.logo,
				"app": row.app,
				"docks": [{"workspace": row.workspace}] if row.workspace else [],
			}
		).insert()
	if rows:
		shown = {row.app for row in rows}
		hidden = [app["app_name"] for app in get_app_data() if app["on_apps_screen"] and app["app_name"] not in shown]
		settings = frappe.get_doc("Nexlify Hidden Apps")
		settings.extend("apps", [{"app": app} for app in hidden])
		settings.save()
	for field in OLD_FIELDS:
		frappe.db.sql_ddl(f"alter table `tab{TABLE}` drop column `{field}`")


def icon_name(row):
	if row.label:
		return row.label
	if row.app:
		return (frappe.get_hooks("app_title", app_name=row.app) or [row.app])[0]
	return frappe.db.get_value("Workspace", row.workspace, "title") or row.workspace

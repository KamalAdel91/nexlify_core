"""The apps screen as arranged in Nexlify Apps Screen Settings: its icons, their order, one dock for each department.

Each row of Icons is an app or a department workspace. With no rows nothing changes.

Frappe's apps screen shows one icon per app, and the dock shows one app's entries. Here each department workspace
the user may open is put on the desk as an app of its own: its title, its route, its icon and the rows of its own
app's dock that open it. Its module's sidebar is moved to it, so on a department page the dock shows that department
only. Who sees a department is the workspace's own Roles; who sees an app is the app's own permission.

An app with no row leaves the apps screen and its shared dock is emptied: its departments are reached through their
own icons. With no icon this user may open, everything stays as Frappe puts it.
"""

import frappe

SETTINGS = "Nexlify Apps Screen Settings"


def boot_session(bootinfo):
	# the desk must always open: until the settings exist (a deploy whose migrate has not run yet) nothing changes
	try:
		rows = frappe.get_cached_doc(SETTINGS).get("icons")
	except frappe.DoesNotExistError:
		frappe.clear_last_message()
		return
	if not rows:
		return

	app_data = bootinfo.get("app_data") or []
	apps = {app.get("app_name"): app for app in app_data}
	icons = [icon for icon in (make_icon(row, bootinfo, apps) for row in rows) if icon]
	if not icons:
		return

	listed = {icon["app_name"] for icon in icons}
	for name, app in apps.items():
		if app.get("on_apps_screen") and name not in listed:
			app["on_apps_screen"] = False
			app["dock"] = []
			(bootinfo.get("dock") or {}).pop(name, None)
	# the screen sorts its icons by this number
	for place, icon in enumerate(icons, 1):
		icon["sequence_id"] = place
	app_data.extend(icon for icon in icons if icon["app_name"] not in apps)


def make_icon(row, bootinfo, apps):
	"""The row's app or department as the boot describes an app; None when this user may not open it."""
	if not row.app:
		return make_department(row, bootinfo, apps)
	app = apps.get(row.app)
	if not app or not app.get("on_apps_screen"):
		return None
	if row.label:
		app["app_title"] = frappe._(row.label)
	if row.logo:
		app["app_logo_url"] = row.logo
	return app


def make_department(row, bootinfo, apps):
	workspace = permitted_workspace(row.workspace)
	owner = apps.get(workspace.app) if workspace else None
	if not owner:
		return None
	route = frappe.scrub(workspace.name).replace("_", "-")
	name = f"{workspace.app}:{route}"
	sidebar = sidebar_of(workspace.module, bootinfo.get("module_sidebars") or {})
	if sidebar and sidebar.get("app") == workspace.app:
		sidebar["app"] = name
	# the owner's dock as arranged on the site and by the user, else as its app ships it
	entries = (bootinfo.get("dock") or {}).get(workspace.app) or owner.get("dock") or []
	return {
		"on_apps_screen": True,
		"app_name": name,
		"app_title": frappe._(row.label or workspace.title or workspace.name),
		"app_route": f"/desk/{route}",
		"desk_route": "",
		"app_logo_url": row.logo or owner.get("app_logo_url"),
		"dock": [entry for entry in entries if not entry.get("hidden") and opens(entry, workspace, sidebar)],
	}


def permitted_workspace(name):
	"""The workspace with its module and its app, None when this user may not open it."""
	from frappe.desk.desktop import Workspace

	workspace = frappe.db.get_value("Workspace", {"name": name, "public": 1}, ["name", "title", "module"], as_dict=True)
	if not workspace or not workspace.module or not Workspace({"name": name}, minimal=True).is_permitted():
		return None
	workspace.app = frappe.db.get_value("Module Def", workspace.module, "app_name")
	return workspace


def sidebar_of(module, sidebars):
	"""The module's sidebar in the boot: under the module's name, else the one titled differently."""
	return sidebars.get(module) or next((s for s in sidebars.values() if s.get("module") == module), None)


def opens(row, workspace, sidebar):
	"""Whether a dock row leads to the workspace: its module's sidebar, or the workspace itself."""
	if row.get("link_type") == "Sidebar":
		return row.get("link_to") in (workspace.module, (sidebar or {}).get("name"))
	return row.get("link_type") == "Workspace" and row.get("link_to") == workspace.name

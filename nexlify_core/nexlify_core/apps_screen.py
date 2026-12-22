"""One apps-screen icon and one dock for each department workspace.

The departments are the rows of Nexlify Apps Screen Settings > Department Icons. With no rows nothing changes.

Frappe's apps screen shows one icon per app, and the dock shows one app's entries. Here each department workspace
the user may open is put on the desk as an app of its own: its title, its route, its icon and the rows of its own
app's dock that open it. Its module's sidebar is moved to it, so on a department page the dock shows that department
only. Who sees a department is the workspace's own Roles.

An app under Hidden App Icons leaves the apps screen and its shared dock is emptied: its departments are reached
through their own icons. With no department this user may open, everything stays as Frappe puts it.
"""

import frappe

SETTINGS = "Nexlify Apps Screen Settings"


def boot_session(bootinfo):
	# the desk must always open: until the settings exist (a deploy whose migrate has not run yet) nothing changes
	try:
		settings = frappe.get_cached_doc(SETTINGS)
	except frappe.DoesNotExistError:
		frappe.clear_last_message()
		return
	if not settings.department_icons:
		return

	app_data = bootinfo.get("app_data") or []
	apps = {app.get("app_name"): app for app in app_data}
	departments = make_departments(settings, bootinfo, apps)
	if not departments:
		return

	hidden = [apps[row.app] for row in settings.hidden_app_icons if row.app in apps]
	for app in hidden:
		app["on_apps_screen"] = False
		app["dock"] = []
		(bootinfo.get("dock") or {}).pop(app["app_name"], None)
	# in the place of the first hidden app, else after every app
	first = min(map(app_data.index, hidden), default=len(app_data) - 1)
	for department in departments:
		department["sequence_id"] = app_data[first].get("sequence_id")
	app_data[first + 1 : first + 1] = departments


def make_departments(settings, bootinfo, apps):
	arranged = bootinfo.get("dock") or {}
	sidebars = bootinfo.get("module_sidebars") or {}
	departments = []
	for workspace in permitted_workspaces(settings):
		owner = apps.get(workspace.app)
		if not owner:
			continue
		route = frappe.scrub(workspace.name).replace("_", "-")
		name = f"{workspace.app}:{route}"
		title = workspace.label or workspace.title or workspace.name
		sidebar = sidebar_of(workspace.module, sidebars)
		# the owner's dock as arranged on the site and by the user, else as its app ships it
		rows = arranged.get(workspace.app) or owner.get("dock") or []
		departments.append(
			{
				"on_apps_screen": True,
				"app_name": name,
				"app_title": frappe._(title),
				"app_route": f"/desk/{route}",
				"desk_route": "",
				"app_logo_url": workspace.logo or owner.get("app_logo_url"),
				"dock": [row for row in rows if not row.get("hidden") and opens(row, workspace, sidebar)],
			}
		)
		if sidebar and sidebar.get("app") == workspace.app:
			sidebar["app"] = name
	return departments


def permitted_workspaces(settings):
	"""The Department Icons the user may open, in their order, each with its workspace's module and app."""
	from frappe.desk.desktop import Workspace

	result = []
	for icon in settings.department_icons:
		row = frappe.db.get_value("Workspace", {"name": icon.workspace, "public": 1}, ["name", "title", "module"], as_dict=True)
		if row and row.module and Workspace({"name": row.name}, minimal=True).is_permitted():
			row.update(label=icon.label, logo=icon.logo, app=frappe.db.get_value("Module Def", row.module, "app_name"))
			result.append(row)
	return result


def sidebar_of(module, sidebars):
	"""The module's sidebar in the boot: under the module's name, else the one titled differently."""
	return sidebars.get(module) or next((s for s in sidebars.values() if s.get("module") == module), None)


def opens(row, workspace, sidebar):
	"""Whether a dock row leads to the workspace: its module's sidebar, or the workspace itself."""
	if row.get("link_type") == "Sidebar":
		return row.get("link_to") in (workspace.module, (sidebar or {}).get("name"))
	return row.get("link_type") == "Workspace" and row.get("link_to") == workspace.name

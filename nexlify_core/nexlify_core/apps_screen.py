"""The apps screen as arranged by the user: each Nexlify App Icon is an icon with its own dock, in the order of
Nexlify Apps Screen Settings; the apps of Nexlify Hidden Apps are not shown. With none of these nothing changes.

Frappe's apps screen shows one icon per app, and the dock shows one app's entries. Here an icon is put on the desk as
an app of its own: its name, its picture and, for each workspace in its Docks, the rows of that workspace's app's dock
that open it. The workspace's module's sidebar is moved to the icon, so on its pages the dock shows that icon's buttons
only. An icon with an App is that app itself, its Docks added after the app's own.

Who sees a button is the workspace's own Roles; who sees an app is the app's own permission. An icon with nothing this
user may open is not shown. The apps with no icon of ours come after the icons, as Frappe orders them. A hidden app
leaves the apps screen and its dock is emptied: its workspaces are reached through the icons that have them.
"""

import frappe

ORDER = "Nexlify Apps Screen Settings"
HIDDEN = "Nexlify Hidden Apps"


def boot_session(bootinfo):
	# the desk must always open: until the settings exist (a deploy whose migrate has not run yet) nothing changes
	try:
		order = [row.get("icon") for row in frappe.get_cached_doc(ORDER).get("icons") or []]
		rows = [frappe.get_cached_doc("Nexlify App Icon", name) for name in order if name]
		hidden = {row.app for row in frappe.get_cached_doc(HIDDEN).get("apps") or []}
	except frappe.DoesNotExistError:
		frappe.clear_last_message()
		return

	app_data = bootinfo.get("app_data") or []
	apps = {app.get("app_name"): app for app in app_data}
	icons = [make_icon(row, bootinfo, apps) for row in rows if row.app not in hidden]
	icons = [icon for icon in icons if icon]
	hide_apps(hidden, bootinfo, apps)

	# the screen sorts its icons by this number
	for app in app_data:
		app["sequence_id"] = (app.get("sequence_id") or 0) + len(icons)
	for place, icon in enumerate(icons, 1):
		icon["sequence_id"] = place
	app_data.extend(icon for icon in icons if icon["app_name"] not in apps)


def hide_apps(hidden, bootinfo, apps):
	for name in hidden & apps.keys():
		apps[name]["on_apps_screen"] = False
		apps[name]["dock"] = []
		(bootinfo.get("dock") or {}).pop(name, None)


def make_icon(icon, bootinfo, apps):
	"""The icon as the boot describes an app; None when this user may open nothing in it."""
	shown = make_app(icon, apps) if icon.app else None
	for row in icon.docks:
		workspace = permitted_workspace(row.workspace)
		if not workspace or workspace.app not in apps:
			continue
		shown = shown or make_shell(icon, workspace, apps)
		add_buttons(shown, row, workspace, bootinfo, apps)
	return shown


def make_app(icon, apps):
	app = apps.get(icon.app)
	if not app or not app.get("on_apps_screen"):
		return None
	app["app_title"] = frappe._(icon.name)
	if icon.logo:
		app["app_logo_url"] = icon.logo
	return app


def make_shell(icon, workspace, apps):
	"""An icon that opens the workspace, its dock still empty."""
	route = frappe.scrub(workspace.name).replace("_", "-")
	return {
		"on_apps_screen": True,
		"app_name": f"{workspace.app}:{route}",
		"app_title": frappe._(icon.name),
		"app_route": f"/desk/{route}",
		"desk_route": "",
		"app_logo_url": icon.logo or apps[workspace.app].get("app_logo_url"),
		"dock": [],
	}


def add_buttons(shown, row, workspace, bootinfo, apps):
	"""Put the workspace's buttons in the icon's dock, after what is there."""
	name = shown["app_name"]
	arranged = (bootinfo.get("dock") or {}).get(name)
	buttons = workspace_buttons(workspace, name, arranged or shown["dock"], bootinfo, apps)
	if row.label:
		buttons = [{**button, "title": frappe._(row.label)} for button in buttons]
	shown["dock"] = [*shown["dock"], *buttons]
	if arranged:
		bootinfo["dock"][name] = [*arranged, *buttons]


def workspace_buttons(workspace, icon_name, present, bootinfo, apps):
	"""The dock rows that open the workspace, its sidebar moved to the icon."""
	sidebar = sidebar_of(workspace.module, bootinfo.get("module_sidebars") or {})
	if sidebar and sidebar.get("app") == workspace.app:
		sidebar["app"] = icon_name
	# the owner's dock as arranged on the site and by the user, else as its app ships it
	entries = (bootinfo.get("dock") or {}).get(workspace.app) or apps[workspace.app].get("dock") or []
	shown = {destination(entry) for entry in present if not entry.get("hidden")}
	buttons = [
		entry
		for entry in entries
		if not entry.get("hidden") and opens(entry, workspace, sidebar) and destination(entry) not in shown
	]
	# no button left for it (hidden on the owner's dock, or its module is already here): one to its own page
	return buttons or [{"link_type": "Workspace", "link_to": workspace.name}]


def destination(entry):
	return entry.get("link_type"), entry.get("link_to")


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

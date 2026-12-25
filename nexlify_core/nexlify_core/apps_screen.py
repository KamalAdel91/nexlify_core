"""The apps screen as arranged by the user: each Nexlify App Icon is an icon with its own dock and its own word in the
links, in the order of Nexlify Apps Screen Settings; the apps of Nexlify Hidden Apps are not shown. With none of these
nothing changes.

Frappe's apps screen shows one icon per app, and a sidebar belongs to one app. Here an icon is put on the desk as an app
of its own, and each sidebar of the modules in it is copied for it, under a name that begins with the icon's word:
`accounting-selling`. Frappe writes a sidebar's name into the links, so one workspace can be in many icons, each with its
own dock and its own link, `/desk/accounting-selling/sales-invoice`. The desk side, which shows that link as
`/desk/accounting/selling/sales-invoice`, is public/js/nexlify_app_icons.bundle.js. An icon with an App is that app
itself, its Docks added after the app's own.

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

	replaced = hidden | {row.app for row in rows if row.app}
	# an icon with no word yet waits for the patch that gives it one
	rows = [row for row in rows if row.app not in hidden and row.get("link_word")]
	desk = Desk(bootinfo, replaced)
	icons = [icon for icon in map(desk.make_icon, rows) if icon]
	desk.hide_apps(hidden)
	desk.place_sidebars()
	desk.place_icons(icons)
	if rows:
		bootinfo.icon_links = desk.icon_links(rows)


class Desk:
	"""The apps, the docks and the sidebars of the boot. The icons are made from them as Frappe sent them."""

	def __init__(self, bootinfo, replaced):
		self.boot = bootinfo
		self.replaced = replaced  # the apps hidden, or icons themselves
		self.app_data = bootinfo.get("app_data") or []
		self.apps = {app.get("app_name"): app for app in self.app_data}
		self.hosts = bootinfo.get("app_rail_host") or {}
		self.sidebars = bootinfo.get("module_sidebars") or {}
		# the dock as arranged on the site and by the user, else as the app ships it
		self.docks = {name: (bootinfo.get("dock") or {}).get(name) or app.get("dock") or [] for name, app in self.apps.items()}
		self.copies = {}  # the icons' own sidebars, by name

	def make_icon(self, icon):
		"""The icon as the boot describes an app; None when this user may open nothing in it."""
		shown = self.make_app(icon) if icon.app else None
		for row in icon.docks:
			workspace = permitted_workspace(row.workspace)
			if not workspace or workspace.app not in self.apps:
				continue
			shown = shown or self.make_shell(icon, workspace)
			buttons = self.workspace_buttons(icon, shown, workspace)
			if row.label:
				buttons = [{**button, "title": frappe._(row.label)} for button in buttons]
			self.add_buttons(shown, buttons)
		return shown

	def make_app(self, icon):
		app = self.apps.get(icon.app)
		if not app or not app.get("on_apps_screen"):
			return None
		own = [name for name, sidebar in self.sidebars.items() if self.host(sidebar.get("app")) == icon.app]
		docked = [entry["link_to"] for entry in self.docks[icon.app] if entry.get("link_type") == "Sidebar"]
		for name in sorted(own, key=lambda name: docked.index(name) if name in docked else len(docked)):
			self.copy_sidebar(name, icon, icon.app)
		app["app_title"] = frappe._(icon.name)
		if icon.logo:
			app["app_logo_url"] = icon.logo
		app["dock"] = [self.own_entry(entry, icon) for entry in app.get("dock") or []]
		arranged = (self.boot.get("dock") or {}).get(icon.app)
		if arranged:
			self.boot["dock"][icon.app] = [self.own_entry(entry, icon) for entry in arranged]
		return app

	def make_shell(self, icon, workspace):
		"""An icon of workspaces, its dock still empty."""
		return {
			"on_apps_screen": True,
			"app_name": f"icon:{icon.link_word}",
			"app_title": frappe._(icon.name),
			"app_route": "/desk",
			"desk_route": "",
			"app_logo_url": icon.logo or self.apps[workspace.app].get("app_logo_url"),
			"dock": [],
		}

	def workspace_buttons(self, icon, shown, workspace):
		"""The dock rows that open the workspace in this icon, its module's sidebars copied for it."""
		names = [name for name, sidebar in self.sidebars.items() if sidebar.get("module") == workspace.module]
		for name in names:
			self.copy_sidebar(name, icon, shown["app_name"])
		entries = [
			self.own_entry(entry, icon)
			for entry in self.docks[workspace.app]
			if not entry.get("hidden") and opens(entry, workspace, names)
		]
		if not entries and names:
			# hidden on its app's own dock: the sidebar that lists the workspace
			listing = next((name for name in names if workspace.name in (self.sidebars[name].get("workspaces") or [])), names[0])
			entries = [{"link_type": "Sidebar", "link_to": own_name(listing, icon)}]
		present = {destination(entry) for entry in self.dock_of(shown) if not entry.get("hidden")}
		buttons = [entry for entry in entries if destination(entry) not in present]
		# its module is already in this dock: a button to its own page
		return buttons or [{"link_type": "Workspace", "link_to": workspace.name}]

	def dock_of(self, shown):
		return (self.boot.get("dock") or {}).get(shown["app_name"]) or shown["dock"]

	def add_buttons(self, shown, buttons):
		shown["dock"] = [*shown["dock"], *buttons]
		arranged = (self.boot.get("dock") or {}).get(shown["app_name"])
		if arranged:
			self.boot["dock"][shown["app_name"]] = [*arranged, *buttons]

	def copy_sidebar(self, name, icon, app_name):
		own = own_name(name, icon)
		# `copy_of` ties the copies of one sidebar together for the desk
		self.copies.setdefault(own, {**self.sidebars[name], "name": own, "app": app_name, "copy_of": name})

	def own_entry(self, entry, icon):
		if entry.get("link_type") == "Sidebar" and own_name(entry.get("link_to"), icon) in self.copies:
			return {**entry, "link_to": own_name(entry["link_to"], icon)}
		return entry

	def icon_links(self, icons):
		"""The words the address bar shows for each icon's sidebar: {"stock-selling": "stock/selling"}. Of all the icons,
		so a link still opens for a user who does not have its icon."""
		links = {}
		for icon in icons:
			for name, app in sidebars_in(icon, [app for app in {icon.app, *self.hosts} if app and self.host(app) == icon.app]):
				word = link_name(name)
				# the same word is said once, unless it is an app's own link or a document's: /desk/warehouse/<name>
				once = word == icon.link_word and self.host(app) in self.replaced and not frappe.db.exists("DocType", name)
				links[own_name(name, icon)] = word if once else f"{icon.link_word}/{word}"
		return links

	def host(self, app):
		"""The app whose dock shows this app's sidebars."""
		return self.hosts.get(app, app)

	def hide_apps(self, hidden):
		for name in hidden & self.apps.keys():
			self.apps[name]["on_apps_screen"] = False
			self.apps[name]["dock"] = []
			(self.boot.get("dock") or {}).pop(name, None)

	def place_sidebars(self):
		"""The icons' sidebars before the others, and what a link with no sidebar opens in: the first icon that has it.

		A sidebar of a replaced app that is in an icon keeps its name only, so a link saved with it still opens, in the
		icon."""
		if not self.copies:
			return
		first = {}
		for own, sidebar in self.copies.items():
			first.setdefault(sidebar["copy_of"], own)
		others = {}
		for name, sidebar in self.sidebars.items():
			if name in first and self.host(sidebar.get("app")) in self.replaced:
				# in no icon's app and empty: the desk moves the link to the icon's sidebar
				sidebar = {**sidebar, "app": f"old:{name}", "items": [], "workspaces": []}
			others[name] = sidebar
		self.boot["module_sidebars"] = {**self.copies, **others}
		for entities in (self.boot.get("canonical_shell") or {}).values():
			for entity, name in entities.items():
				entities[entity] = first.get(name, name)
		for entity, name in (self.boot.get("entity_module") or {}).items():
			self.boot["entity_module"][entity] = first.get(name, name)
		if self.boot.get("home_shell"):
			self.boot["home_shell"] = first.get(self.boot["home_shell"], self.boot["home_shell"])

	def place_icons(self, icons):
		# the screen sorts its icons by this number
		for app in self.app_data:
			app["sequence_id"] = (app.get("sequence_id") or 0) + len(icons)
		for place, icon in enumerate(icons, 1):
			icon["sequence_id"] = place
		self.app_data.extend(icon for icon in icons if icon["app_name"] not in self.apps)


def own_name(name, icon):
	return f"{icon.link_word}-{link_name(name)}"


def sidebars_in(icon, apps):
	"""The sidebars of the icon's workspaces and of its `apps`, each with its app, whoever the user is."""
	names = [row.workspace for row in icon.docks]
	modules = set(frappe.get_all("Workspace", filters={"name": ["in", names]}, pluck="module")) if names else set()
	filters = [["name", "in", modules], ["app_name", "in", apps]]
	owners = dict(frappe.get_all("Module Def", or_filters=filters, fields=["name", "app_name"], as_list=True))
	sidebars = frappe.get_all("Sidebar", filters={"module": ["in", list(owners)]}, fields=["name", "module"])
	# a module with no Sidebar of its own has one under its name
	return [*owners.items(), *((sidebar.name, owners[sidebar.module]) for sidebar in sidebars)]


def link_name(sidebar):
	"""A sidebar's name as Frappe writes it in a link (`shell_slug`)."""
	return "-".join(sidebar.lower().replace("&", " and ").split())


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


def opens(entry, workspace, sidebars):
	"""Whether a dock row leads to the workspace: a sidebar of its module, or the workspace itself."""
	if entry.get("link_type") == "Sidebar":
		return entry.get("link_to") in sidebars
	return entry.get("link_type") == "Workspace" and entry.get("link_to") == workspace.name

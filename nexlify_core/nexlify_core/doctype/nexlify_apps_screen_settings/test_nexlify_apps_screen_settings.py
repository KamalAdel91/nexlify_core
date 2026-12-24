"""The apps screen: with no icons the desk stays as Frappe makes it; else its icons, in their order."""

import unittest
from unittest.mock import patch

import frappe

from nexlify_core.nexlify_core import apps_screen

WORKSPACES = {
	"Sales": ("Sales", "one"),
	"Offers": ("Sales", "one"),
	"Stock": ("Stock", "one"),
	"Benefits": ("Pay and Benefits", "two"),
}


def icon(name, *docks, **fields):
	rows = [frappe._dict(workspace=dock) if isinstance(dock, str) else frappe._dict(dock) for dock in docks]
	return frappe._dict(name=name, docks=rows, **fields)


def shell(name):
	return {"link_type": "Sidebar", "link_to": name}


def permitted_workspace(name):
	if name in WORKSPACES:
		module, owner = WORKSPACES[name]
		return frappe._dict(name=name, title=name, module=module, app=owner)


class TestAppsScreen(unittest.TestCase):
	def boot(self, *icons, hidden=()):
		"""The apps after the boot, as a user who may open WORKSPACES gets them."""
		self.bootinfo = frappe._dict(
			app_data=[
				{"app_name": "one", "app_title": "One", "on_apps_screen": True, "app_logo_url": "one.svg", "sequence_id": 1000, "dock": [shell("Sales"), shell("Stock")]},
				{"app_name": "two", "app_title": "Two", "on_apps_screen": True, "app_logo_url": "two.svg", "sequence_id": 2, "dock": [shell("Pay & Benefits")]},
				{"app_name": "mounted", "app_title": "Mounted", "on_apps_screen": False, "sequence_id": 100, "dock": [shell("Cheques")]},
			],
			dock={"one": [shell("Stock"), shell("Sales")]},
			module_sidebars={
				"Sales": {"name": "Sales", "module": "Sales", "app": "one"},
				"Pay & Benefits": {"name": "Pay & Benefits", "module": "Pay and Benefits", "app": "two"},
			},
		)
		names = frappe._dict(icons=[frappe._dict(icon=icon.name) for icon in icons])
		docs = {apps_screen.ORDER: names, apps_screen.HIDDEN: frappe._dict(apps=[frappe._dict(app=app) for app in hidden]), **{icon.name: icon for icon in icons}}
		with (
			patch.object(frappe, "get_cached_doc", side_effect=lambda doctype, name=None: docs[name or doctype]),
			patch.object(apps_screen, "permitted_workspace", permitted_workspace),
		):
			apps_screen.boot_session(self.bootinfo)
		return {app["app_name"]: app for app in self.bootinfo.app_data}

	def screen(self):
		"""The titles on the screen, sorted as the desk sorts them."""
		shown = [app for app in self.bootinfo.app_data if app["on_apps_screen"]]
		return [app["app_title"] for app in sorted(shown, key=lambda app: app["sequence_id"])]

	def test_with_no_icons_nothing_changes(self):
		apps = self.boot()
		self.assertEqual(self.screen(), ["Two", "One"])
		self.assertEqual(len(apps["one"]["dock"]), 2)

	def test_before_the_settings_exist_the_desk_opens(self):
		bootinfo = frappe._dict(app_data=[{"app_name": "one"}])
		with patch.object(frappe, "get_cached_doc", side_effect=frappe.DoesNotExistError):
			apps_screen.boot_session(bootinfo)
		self.assertEqual(bootinfo.app_data, [{"app_name": "one"}])

	def test_the_screen_follows_the_order(self):
		self.boot(icon("Store", "Stock"), icon("First", app="one"), icon("Shop", "Sales"))
		self.assertEqual(self.screen(), ["Store", "First", "Shop", "Two"])

	def test_a_hidden_app_is_not_shown(self):
		apps = self.boot(icon("Shop", "Sales"), icon("Second", app="two"), hidden=["one"])
		self.assertEqual(self.screen(), ["Shop", "Second"])
		self.assertEqual(apps["one"]["dock"], [])
		self.assertNotIn("one", self.bootinfo.dock)
		self.assertEqual(apps["mounted"]["dock"], [shell("Cheques")])

	def test_hidden_apps_without_icons(self):
		self.boot(hidden=["one", "gone"])
		self.assertEqual(self.screen(), ["Two"])

	def test_an_icon_of_a_hidden_app(self):
		self.boot(icon("First", app="one"), hidden=["one"])
		self.assertEqual(self.screen(), ["Two"])

	def test_what_the_user_may_not_open(self):
		self.boot(icon("Hidden", "Secret"), icon("Mounted", app="mounted"), icon("Gone", app="gone"), icon("Second", app="two"))
		self.assertEqual(self.screen(), ["Second", "One"])
		apps = self.boot(icon("Hidden", "Secret"))
		self.assertEqual(self.screen(), ["Two", "One"])
		self.assertEqual(len(apps["one"]["dock"]), 2)

	def test_the_docks_of_an_icon(self):
		apps = self.boot(icon("Shop", "Sales", {"workspace": "Stock", "label": "Store"}, "Benefits"))
		self.assertEqual(apps["one:sales"]["dock"], [shell("Sales"), {**shell("Stock"), "title": "Store"}, shell("Pay & Benefits")])
		self.assertEqual(self.bootinfo.module_sidebars["Sales"]["app"], "one:sales")
		self.assertEqual(self.bootinfo.module_sidebars["Pay & Benefits"]["app"], "one:sales")

	def test_the_first_dock_the_user_may_open_leads(self):
		apps = self.boot(icon("Office", "Secret", "Stock", "Sales"))
		self.assertEqual(self.screen(), ["Office", "Two", "One"])
		self.assertEqual(apps["one:stock"]["dock"], [shell("Stock"), shell("Sales")])

	def test_docks_added_to_an_app(self):
		apps = self.boot(icon("First", "Benefits", app="one"))
		self.assertEqual(apps["one"]["dock"], [shell("Sales"), shell("Stock"), shell("Pay & Benefits")])
		self.assertEqual(self.bootinfo.dock["one"], [shell("Stock"), shell("Sales"), shell("Pay & Benefits")])

	def test_two_workspaces_of_one_module(self):
		apps = self.boot(icon("Shop", "Sales", "Offers"))
		self.assertEqual(apps["one:sales"]["dock"], [shell("Sales"), {"link_type": "Workspace", "link_to": "Offers"}])

	def test_picture(self):
		apps = self.boot(icon("Shop", "Sales", logo="/files/mine.svg"), icon("Store", "Stock"))
		self.assertEqual(apps["one:sales"]["app_logo_url"], "/files/mine.svg")
		self.assertEqual(apps["one:stock"]["app_logo_url"], "one.svg")

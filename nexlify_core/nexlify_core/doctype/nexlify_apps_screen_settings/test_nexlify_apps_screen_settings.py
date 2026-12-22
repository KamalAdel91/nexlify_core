"""Icons of the apps screen: with no rows the desk stays as Frappe makes it; else its rows, in their order."""

import unittest
from unittest.mock import patch

import frappe

from nexlify_core.nexlify_core import apps_screen
from nexlify_core.patches.v16 import apps_screen_one_table

WORKSPACES = {
	"Sales": ("Sales", "one"),
	"Stock": ("Stock", "one"),
	"Benefits": ("Pay and Benefits", "two"),
}


def department(workspace, **fields):
	return frappe._dict(workspace=workspace, **fields)


def app(name, **fields):
	return frappe._dict(app=name, **fields)


def shell(name):
	return {"link_type": "Sidebar", "link_to": name}


def permitted_workspace(name):
	if name in WORKSPACES:
		module, owner = WORKSPACES[name]
		return frappe._dict(name=name, title=name, module=module, app=owner)


class TestAppsScreen(unittest.TestCase):
	def boot(self, rows):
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
		with (
			patch.object(frappe, "get_cached_doc", return_value=frappe._dict(icons=rows)),
			patch.object(apps_screen, "permitted_workspace", permitted_workspace),
		):
			apps_screen.boot_session(self.bootinfo)
		return {app["app_name"]: app for app in self.bootinfo.app_data}

	def screen(self):
		"""The names on the screen, sorted as the desk sorts them."""
		shown = [app for app in self.bootinfo.app_data if app["on_apps_screen"]]
		return [app["app_name"] for app in sorted(shown, key=lambda app: app["sequence_id"])]

	def test_with_no_rows_nothing_changes(self):
		apps = self.boot([])
		self.assertEqual(self.screen(), ["two", "one"])
		self.assertEqual(len(apps["one"]["dock"]), 2)

	def test_before_the_settings_exist_the_desk_opens(self):
		bootinfo = frappe._dict(app_data=[{"app_name": "one"}])
		with patch.object(frappe, "get_cached_doc", side_effect=frappe.DoesNotExistError):
			apps_screen.boot_session(bootinfo)
		self.assertEqual(bootinfo.app_data, [{"app_name": "one"}])

	def test_the_screen_follows_the_rows(self):
		self.boot([department("Stock"), app("one"), department("Sales"), app("two")])
		self.assertEqual(self.screen(), ["one:stock", "one", "one:sales", "two"])
		self.boot([app("two"), department("Sales"), app("one"), department("Stock")])
		self.assertEqual(self.screen(), ["two", "one:sales", "one", "one:stock"])

	def test_an_app_with_no_row_is_not_shown(self):
		apps = self.boot([department("Sales"), app("two")])
		self.assertEqual(self.screen(), ["one:sales", "two"])
		self.assertEqual(apps["one"]["dock"], [])
		self.assertNotIn("one", self.bootinfo.dock)
		self.assertEqual(apps["mounted"]["dock"], [shell("Cheques")])

	def test_what_the_user_may_not_open(self):
		self.boot([department("Secret"), app("mounted"), app("gone"), app("two")])
		self.assertEqual(self.screen(), ["two"])
		apps = self.boot([department("Secret")])
		self.assertEqual(self.screen(), ["two", "one"])
		self.assertEqual(len(apps["one"]["dock"]), 2)

	def test_a_department_has_its_own_dock_and_sidebar(self):
		apps = self.boot([department("Sales"), app("one")])
		self.assertEqual(apps["one:sales"]["dock"], [shell("Sales")])
		self.assertEqual(self.bootinfo.module_sidebars["Sales"]["app"], "one:sales")
		self.assertEqual(len(apps["one"]["dock"]), 2)

	def test_a_sidebar_titled_differently_from_its_module(self):
		apps = self.boot([department("Benefits")])
		self.assertEqual(apps["two:benefits"]["dock"], [shell("Pay & Benefits")])
		self.assertEqual(self.bootinfo.module_sidebars["Pay & Benefits"]["app"], "two:benefits")

	def test_name_and_picture(self):
		apps = self.boot([department("Sales", label="Shop", logo="/files/mine.svg"), department("Stock"), app("two", label="Second")])
		shown = {name: (a["app_title"], a["app_logo_url"]) for name, a in apps.items() if a["on_apps_screen"]}
		self.assertEqual(shown, {"one:sales": ("Shop", "/files/mine.svg"), "one:stock": ("Stock", "one.svg"), "two": ("Second", "two.svg")})


class TestOneTablePatch(unittest.TestCase):
	def arrange(self, hidden):
		apps = [
			{"app_name": "framework", "on_apps_screen": True, "sequence_id": 1000},
			{"app_name": "erp", "on_apps_screen": True, "sequence_id": 1},
			{"app_name": "mounted", "on_apps_screen": False, "sequence_id": 100},
			{"app_name": "hr", "on_apps_screen": True, "sequence_id": 2},
			{"app_name": "crm", "on_apps_screen": True, "sequence_id": 100},
		]
		with patch.object(apps_screen_one_table, "get_app_data", return_value=apps):
			rows = apps_screen_one_table.arrange([{"workspace": "Sales"}, {"workspace": "Stock"}], hidden)
		return [row.get("app") or row["workspace"] for row in rows]

	def test_departments_in_the_place_of_the_first_hidden_app(self):
		self.assertEqual(self.arrange(["framework", "erp"]), ["Sales", "Stock", "hr", "crm"])
		self.assertEqual(self.arrange(["crm"]), ["erp", "hr", "Sales", "Stock", "framework"])
		self.assertEqual(self.arrange([]), ["erp", "hr", "crm", "framework", "Sales", "Stock"])

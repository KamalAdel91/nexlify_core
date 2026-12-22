"""Department Icons: with no rows the desk stays as Frappe makes it; each row is an icon with a dock of its own."""

import unittest
from unittest.mock import patch

import frappe

from nexlify_core.nexlify_core import apps_screen


def icon(workspace, module, app, **fields):
	return frappe._dict(name=workspace, title=workspace, module=module, app=app, **fields)


def shell(name):
	return {"link_type": "Sidebar", "link_to": name}


class TestDepartmentIcons(unittest.TestCase):
	def boot(self, icons, hidden=()):
		"""The apps after the boot, as a site with these permitted icons and hidden apps gets them."""
		settings = frappe._dict(department_icons=icons, hidden_app_icons=[frappe._dict(app=app) for app in hidden])
		self.bootinfo = frappe._dict(
			app_data=[
				{"app_name": "one", "on_apps_screen": True, "app_logo_url": "one.svg", "sequence_id": 1, "dock": [shell("Sales"), shell("Stock")]},
				{"app_name": "two", "on_apps_screen": True, "app_logo_url": "two.svg", "sequence_id": 2, "dock": [shell("Pay & Benefits")]},
				{"app_name": "three", "on_apps_screen": True, "app_logo_url": "three.svg", "sequence_id": 3, "dock": []},
			],
			dock={},
			module_sidebars={
				"Sales": {"name": "Sales", "module": "Sales", "app": "one"},
				"Pay & Benefits": {"name": "Pay & Benefits", "module": "Pay and Benefits", "app": "two"},
			},
		)
		with (
			patch.object(frappe, "get_cached_doc", return_value=settings),
			patch.object(apps_screen, "permitted_workspaces", return_value=icons),
		):
			apps_screen.boot_session(self.bootinfo)
		return {app["app_name"]: app for app in self.bootinfo.app_data}

	def test_with_no_rows_nothing_changes(self):
		apps = self.boot([], hidden=["one"])
		self.assertEqual(list(apps), ["one", "two", "three"])
		self.assertTrue(apps["one"]["on_apps_screen"])
		self.assertEqual(len(apps["one"]["dock"]), 2)

	def test_before_the_settings_exist_the_desk_opens(self):
		bootinfo = frappe._dict(app_data=[{"app_name": "one"}])
		with patch.object(frappe, "get_cached_doc", side_effect=frappe.DoesNotExistError):
			apps_screen.boot_session(bootinfo)
		self.assertEqual(bootinfo.app_data, [{"app_name": "one"}])

	def test_a_department_has_its_own_dock_and_sidebar(self):
		apps = self.boot([icon("Sales", "Sales", "one")])
		self.assertEqual(apps["one:sales"]["dock"], [shell("Sales")])
		self.assertEqual(self.bootinfo.module_sidebars["Sales"]["app"], "one:sales")
		self.assertTrue(apps["one"]["on_apps_screen"])

	def test_a_sidebar_titled_differently_from_its_module(self):
		apps = self.boot([icon("Benefits", "Pay and Benefits", "two")])
		self.assertEqual(apps["two:benefits"]["dock"], [shell("Pay & Benefits")])
		self.assertEqual(self.bootinfo.module_sidebars["Pay & Benefits"]["app"], "two:benefits")

	def test_name_and_picture(self):
		apps = self.boot([icon("Sales", "Sales", "one", label="Shop", logo="/files/mine.svg"), icon("Stock", "Stock", "one")])
		self.assertEqual((apps["one:sales"]["app_title"], apps["one:sales"]["app_logo_url"]), ("Shop", "/files/mine.svg"))
		self.assertEqual((apps["one:stock"]["app_title"], apps["one:stock"]["app_logo_url"]), ("Stock", "one.svg"))

	def test_departments_take_the_place_of_the_hidden_app(self):
		apps = self.boot([icon("Sales", "Sales", "one"), icon("Stock", "Stock", "one")], hidden=["two", "gone"])
		self.assertEqual(list(apps), ["one", "two", "one:sales", "one:stock", "three"])
		self.assertFalse(apps["two"]["on_apps_screen"])
		self.assertEqual(apps["two"]["dock"], [])
		self.assertEqual(apps["one:sales"]["sequence_id"], 2)

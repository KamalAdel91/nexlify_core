"""The apps screen: with no icons the desk stays as Frappe makes it; else its icons, in their order."""

import sys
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

OTHER_SIDEBARS = {}
DOCTYPES = set()


def icon(name, *docks, **fields):
	rows = [frappe._dict(workspace=dock) if isinstance(dock, str) else frappe._dict(dock) for dock in docks]
	return frappe._dict(name=name, link_word=name.lower(), docks=rows, **fields)


def shell(name):
	return {"link_type": "Sidebar", "link_to": name}


def permitted_workspace(name):
	if name in WORKSPACES:
		module, owner = WORKSPACES[name]
		return frappe._dict(name=name, title=name, module=module, app=owner)


def sidebars_in(icon, apps):
	found = [WORKSPACES[row.workspace] for row in icon.docks if row.workspace in WORKSPACES]
	return [*found, *((module, app) for module, app in WORKSPACES.values() if app in apps)]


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
				**OTHER_SIDEBARS,
				"Sales": {"name": "Sales", "module": "Sales", "app": "one", "items": ["list"], "workspaces": ["Sales", "Offers"]},
				"Stock": {"name": "Stock", "module": "Stock", "app": "one", "items": ["list"], "workspaces": ["Stock"]},
				"Pay & Benefits": {"name": "Pay & Benefits", "module": "Pay and Benefits", "app": "two"},
			},
			canonical_shell={"DocType": {"Order": "Sales", "Payslip": "Pay & Benefits"}},
			entity_module={"Order": "Sales"},
			home_shell="Sales",
		)
		names = frappe._dict(icons=[frappe._dict(icon=icon.name) for icon in icons])
		docs = {apps_screen.ORDER: names, apps_screen.HIDDEN: frappe._dict(apps=[frappe._dict(app=app) for app in hidden]), **{icon.name: icon for icon in icons}}
		with (
			patch.object(frappe, "get_cached_doc", side_effect=lambda doctype, name=None: docs[name or doctype]),
			patch.object(apps_screen, "permitted_workspace", permitted_workspace),
			patch.object(apps_screen, "sidebars_in", sidebars_in),
			patch.object(frappe, "db", frappe._dict(exists=lambda doctype, name: name in DOCTYPES)),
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
		self.assertEqual(
			apps["icon:shop"]["dock"],
			[shell("shop-sales"), {**shell("shop-stock"), "title": "Store"}, shell("shop-pay-and-benefits")],
		)
		copy = self.bootinfo.module_sidebars["shop-pay-and-benefits"]
		self.assertEqual((copy["name"], copy["app"], copy["copy_of"]), ("shop-pay-and-benefits", "icon:shop", "Pay & Benefits"))

	def test_one_workspace_in_many_icons(self):
		apps = self.boot(icon("Shop", "Sales", "Stock"), icon("Store", "Stock", "Sales"), hidden=["one"])
		self.assertEqual(self.screen(), ["Shop", "Store", "Two"])
		self.assertEqual(apps["icon:shop"]["dock"], [shell("shop-sales"), shell("shop-stock")])
		self.assertEqual(apps["icon:store"]["dock"], [shell("store-stock"), shell("store-sales")])
		# a link with no icon opens in the first one that has it
		self.assertEqual(self.bootinfo.canonical_shell["DocType"], {"Order": "shop-sales", "Payslip": "Pay & Benefits"})
		self.assertEqual((self.bootinfo.entity_module["Order"], self.bootinfo.home_shell), ("shop-sales", "shop-sales"))

	def test_the_first_dock_the_user_may_open_leads(self):
		apps = self.boot(icon("Office", "Secret", "Stock", "Sales"))
		self.assertEqual(self.screen(), ["Office", "Two", "One"])
		self.assertEqual(apps["icon:office"]["dock"], [shell("office-stock"), shell("office-sales")])

	def test_an_app_with_docks_added(self):
		apps = self.boot(icon("First", "Benefits", app="one"))
		self.assertEqual(apps["one"]["dock"], [shell("first-sales"), shell("first-stock"), shell("first-pay-and-benefits")])
		self.assertEqual(self.bootinfo.dock["one"], [shell("first-stock"), shell("first-sales"), shell("first-pay-and-benefits")])
		self.assertEqual(self.bootinfo.module_sidebars["first-sales"]["app"], "one")

	def test_the_sidebars_an_icon_replaces(self):
		self.boot(icon("Shop", "Sales"), hidden=["one"])
		sidebars = self.bootinfo.module_sidebars
		self.assertEqual(list(sidebars)[0], "shop-sales")
		self.assertEqual((sidebars["Sales"]["items"], sidebars["Sales"]["workspaces"]), ([], []))
		self.assertEqual(sidebars["Stock"]["items"], ["list"])
		# the app still has its own icon and dock
		self.boot(icon("Shop", "Sales"))
		self.assertEqual(self.bootinfo.module_sidebars["Sales"]["items"], ["list"])

	def test_the_links_shown(self):
		self.boot(icon("Stock", "Stock", "Sales"), icon("Shop", "Stock"), icon("Second", app="two"), hidden=["one"])
		self.assertEqual(
			self.bootinfo.icon_links,
			{"stock-stock": "stock", "stock-sales": "stock/sales", "shop-stock": "shop/stock", "second-pay-and-benefits": "second/pay-and-benefits"},
		)
		# a document may have the word, or the app still shows its own sidebar
		with patch.object(sys.modules[__name__], "DOCTYPES", {"Stock"}):
			self.boot(icon("Stock", "Stock"), hidden=["one"])
		self.assertEqual(self.bootinfo.icon_links, {"stock-stock": "stock/stock"})
		self.boot(icon("Stock", "Stock"))
		self.assertEqual(self.bootinfo.icon_links, {"stock-stock": "stock/stock"})

	def test_a_module_with_two_sidebars(self):
		# an old sidebar under the module's name, beside the app's own one with another title
		with patch.dict(OTHER_SIDEBARS, {"Old Benefits": {"name": "Old Benefits", "module": "Pay and Benefits", "app": "two"}}):
			apps = self.boot(icon("Shop", "Sales", "Benefits"), hidden=["one", "two"])
		self.assertEqual(apps["icon:shop"]["dock"], [shell("shop-sales"), shell("shop-pay-and-benefits")])
		for name in ("shop-pay-and-benefits", "shop-old-benefits"):
			self.assertEqual(self.bootinfo.module_sidebars[name]["app"], "icon:shop")

	def test_two_workspaces_of_one_module(self):
		apps = self.boot(icon("Shop", "Sales", "Offers"))
		self.assertEqual(apps["icon:shop"]["dock"], [shell("shop-sales"), {"link_type": "Workspace", "link_to": "Offers"}])

	def test_picture(self):
		apps = self.boot(icon("Shop", "Sales", logo="/files/mine.svg"), icon("Store", "Stock"))
		self.assertEqual(apps["icon:shop"]["app_logo_url"], "/files/mine.svg")
		self.assertEqual(apps["icon:store"]["app_logo_url"], "one.svg")

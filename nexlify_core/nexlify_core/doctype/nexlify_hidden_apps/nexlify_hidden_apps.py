import frappe
from frappe import _
from frappe.model.document import Document


class NexlifyHiddenApps(Document):
	def validate(self):
		installed = frappe.get_installed_apps()
		seen = set()
		for row in self.apps:
			if row.app not in installed:
				frappe.throw(_("Row {0}: {1} is not an installed app").format(row.idx, row.app))
			if row.app in seen:
				frappe.throw(_("Row {0}: {1} is already in the list").format(row.idx, row.app))
			seen.add(row.app)

	def on_update(self):
		# the apps screen is part of each user's cached boot
		frappe.clear_cache()

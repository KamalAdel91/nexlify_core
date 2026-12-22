import frappe
from frappe import _
from frappe.model.document import Document


class NexlifyAppsScreenSettings(Document):
	def validate(self):
		installed = frappe.get_installed_apps()
		for row in self.icons:
			if bool(row.app) == bool(row.workspace):
				frappe.throw(_("Row {0}: choose an App or a Workspace, one of them").format(row.idx))
			if row.app and row.app not in installed:
				frappe.throw(_("Row {0}: {1} is not an installed app").format(row.idx, row.app))

	def on_update(self):
		# the apps screen is part of each user's cached boot
		frappe.clear_cache()

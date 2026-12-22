import frappe
from frappe.model.document import Document


class NexlifyAppsScreenSettings(Document):
	def on_update(self):
		# the apps screen is part of each user's cached boot
		frappe.clear_cache()

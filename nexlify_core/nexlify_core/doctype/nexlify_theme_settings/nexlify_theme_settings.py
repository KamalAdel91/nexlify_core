import frappe
from frappe.model.document import Document

from nexlify_core.nexlify_core.themes import give_site_choices


class NexlifyThemeSettings(Document):
	def on_update(self):
		give_site_choices(self)
		# boot info is cached per user, so clear it for the change to apply on refresh
		frappe.clear_cache()

import frappe
from frappe.model.document import Document

from nexlify_core.nexlify_core.themes import check_color, give_site_choices


class NexlifyThemeSettings(Document):
	def validate(self):
		for field in ("default_accent", "default_sidebar"):
			if self.get(field):
				self.set(field, check_color(self.get(field)))

	def on_update(self):
		give_site_choices(self)
		# boot info is cached per user, so clear it for the change to apply on refresh
		frappe.clear_cache()

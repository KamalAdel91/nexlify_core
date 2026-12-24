import frappe
from frappe import _
from frappe.model.document import Document


class NexlifyAppsScreenSettings(Document):
	def validate(self):
		seen = set()
		for row in self.icons:
			if row.icon in seen:
				frappe.throw(_("Row {0}: {1} is already in the list").format(row.idx, row.icon))
			seen.add(row.icon)
		# the list is the order only: an icon goes by deleting it, not by taking its row off
		for name in frappe.get_all("Nexlify App Icon", order_by="creation", pluck="name"):
			if name not in seen and name != self.flags.deleted_icon:
				self.append("icons", {"icon": name})
		for place, row in enumerate(self.icons, 1):
			row.idx = place

	def on_update(self):
		# the apps screen is part of each user's cached boot
		frappe.clear_cache()

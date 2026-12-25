import re

import frappe
from frappe import _
from frappe.model.document import Document

SETTINGS = "Nexlify Apps Screen Settings"


class NexlifyAppIcon(Document):
	def validate(self):
		if not self.app and not self.docks:
			frappe.throw(_("Add a row in Docks, or choose an App"))
		self.validate_app()
		self.validate_docks()
		self.set_link_word()

	def validate_app(self):
		if not self.app:
			return
		if self.app not in frappe.get_installed_apps():
			frappe.throw(_("{0} is not an installed app").format(self.app))
		other = frappe.db.get_value(self.doctype, {"app": self.app, "name": ["!=", self.name]})
		if other:
			frappe.throw(_("{0} already has an icon: {1}").format(self.app, other))

	def validate_docks(self):
		names = [row.workspace for row in self.docks]
		repeated = next((name for name in names if names.count(name) > 1), None)
		if repeated:
			frappe.throw(_("{0} is in Docks twice").format(repeated))

	def set_link_word(self):
		"""The word given, else the name's; a name with no Latin letters takes its app's or first workspace's."""
		if self.link_word:
			self.link_word = to_link_word(self.link_word)
			if not self.link_word:
				frappe.throw(_("Link Word: use English letters and numbers"))
			other = self.icon_with(self.link_word)
			if other:
				frappe.throw(_("The Link Word {0} is taken by the icon {1}").format(self.link_word, other))
			return
		sources = [self.icon_name, self.app, *(row.workspace for row in self.docks), "icon"]
		base = next(word for word in map(to_link_word, sources) if word)
		word, number = base, 1
		while self.icon_with(word):
			number += 1
			word = f"{base}-{number}"
		self.link_word = word

	def icon_with(self, word):
		return frappe.db.get_value(self.doctype, {"link_word": word, "name": ["!=", self.name]})

	def after_insert(self):
		# it adds the icons it does not have yet
		frappe.get_doc(SETTINGS).save()

	def on_update(self):
		# the apps screen is part of each user's cached boot
		frappe.clear_cache()

	def after_rename(self, old, new, merge=False):
		frappe.clear_cache()

	def on_trash(self):
		settings = frappe.get_doc(SETTINGS)
		settings.icons = [row for row in settings.icons if row.icon != self.name]
		settings.flags.deleted_icon = self.name
		settings.save()


def to_link_word(text):
	return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")

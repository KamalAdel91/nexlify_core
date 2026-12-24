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

	def validate_app(self):
		if not self.app:
			return
		if self.app not in frappe.get_installed_apps():
			frappe.throw(_("{0} is not an installed app").format(self.app))
		other = frappe.db.get_value(self.doctype, {"app": self.app, "name": ["!=", self.name]})
		if other:
			frappe.throw(_("{0} already has an icon: {1}").format(self.app, other))

	def validate_docks(self):
		"""The desk ties a module's sidebar to one dock, so all of a module's workspaces go in one icon."""
		names = [row.workspace for row in self.docks]
		repeated = next((name for name in names if names.count(name) > 1), None)
		if repeated:
			frappe.throw(_("{0} is in Docks twice").format(repeated))
		modules = frappe.get_all("Workspace", filters={"name": ["in", names]}, pluck="module")
		dock = frappe.qb.DocType("Nexlify App Icon Dock")
		workspace = frappe.qb.DocType("Workspace")
		taken = (
			frappe.qb.from_(dock)
			.join(workspace)
			.on(workspace.name == dock.workspace)
			.select(dock.workspace, dock.parent, workspace.module)
			.where((dock.parent != self.name) & workspace.module.isin(modules or [""]))
			.limit(1)
		).run(as_dict=True)
		if taken:
			frappe.throw(
				_("The icon {0} already has {1}, of the module {2}: a module goes in one icon only").format(
					taken[0].parent, taken[0].workspace, taken[0].module
				)
			)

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

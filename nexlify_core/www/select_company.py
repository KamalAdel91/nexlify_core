import frappe
from frappe import _
from frappe.core.doctype.navbar_settings.navbar_settings import get_app_logo

from nexlify_core.nexlify_core.active_company import (
	PICKER_PATH,
	SESSION_KEY,
	applies_to,
	get_allowed_companies,
	safe_redirect_target,
)

no_cache = 1


def get_context(context):
	redirect_to = safe_redirect_target(frappe.form_dict.get("redirect-to"))

	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = f"/login?redirect-to={PICKER_PATH}"
		raise frappe.Redirect

	# Feature off or user exempt: nothing to pick, carry on.
	if not applies_to():
		frappe.local.flags.redirect_location = redirect_to
		raise frappe.Redirect

	context.no_header = 1
	context.no_breadcrumbs = 1
	context.title = _("Choose Company")
	context.logo = get_app_logo()
	companies = get_allowed_companies()
	# Indent each company under its parent, when the parent is in the list too.
	by_name = {c.name: c for c in companies}
	for c in companies:
		depth, parent = 0, c.parent_company
		while parent in by_name and depth < 6:
			depth += 1
			parent = by_name[parent].parent_company
		c.depth = depth
	context.companies = companies
	context.active = (frappe.session.data or {}).get(SESSION_KEY)
	context.redirect_to = redirect_to
	return context

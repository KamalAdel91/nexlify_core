import frappe

SETTINGS = "Nexlify Theme Settings"
# Frappe's own look, so nothing changes until the site chooses
ORIGINAL = {
	"default_pane": "Dark",
	"default_mode": "Light",
	"default_layout": "Compact",
	"default_dock": "Pinned",
}


def execute():
	"""Names Frappe's original look "frappe" (it was "none"), and fills the new site defaults."""
	if frappe.db.get_single_value(SETTINGS, "default_theme") == "none":
		frappe.db.set_single_value(SETTINGS, "default_theme", "frappe")
	frappe.db.set_value("DefaultValue", {"defkey": "nexlify_theme", "defvalue": "none"}, "defvalue", "frappe")
	for field, value in ORIGINAL.items():
		if not frappe.db.get_single_value(SETTINGS, field):
			frappe.db.set_single_value(SETTINGS, field, value)
	frappe.clear_cache()

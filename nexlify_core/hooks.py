app_name = "nexlify_core"
app_title = "Nexlify Core"
app_publisher = "Kamal Adel"
app_description = "Nexlify Core"
app_email = "Kamal.adel@outlook.com"
app_license = "mit"

# ---------------------------------------------------------------------------
# Desk assets
# ---------------------------------------------------------------------------

app_include_js = [
	# Home Page Rule: keeps users without desktop access off the desk root
	"/assets/nexlify_core/js/nexlify_home_guard.js",
	# Dashboard filter bar
	"/assets/nexlify_core/js/nexlify_dashboard_filter.js",
	# Floating Raven chat button
	"/assets/nexlify_core/js/raven_float.js",
	# Active Company: company pill/switcher, locks Company on forms and reports
	"/assets/nexlify_core/js/nexlify_active_company.js",
	# Themes: the list and the scenes; on, off and the site's default in Nexlify Theme Settings
	"nexlify_themes.bundle.js",
	# App Icons: each icon's own word in the links
	"nexlify_app_icons.bundle.js",
	# Reports: the report views' styling and layout fixes; on and off in Nexlify Reports Settings
	"nexlify_reports.bundle.js",
	# Send WhatsApp button in every form's activity bar, next to New Email
	"nexlify_whatsapp.bundle.js",
	# Search box in every page's header, off until ticked in Nexlify Core Settings
	"nexlify_page_search.bundle.js",
	# Full Screen button in every page's header, off until ticked in Nexlify Core Settings
	"nexlify_focus_mode.bundle.js",
	# Link fields as buttons with a search panel, off until ticked in Nexlify Core Settings
	"nexlify_link_click.bundle.js",
	# Nexlify Report View: the report table that never shakes, with Layout and Group By; off until ticked in Nexlify Reports Settings
	"nexlify_report_view.bundle.js",
	# Frappe's Add Column: added columns stay until the user leaves the report, join the Report View's columns,
	# and offer "Document line" fields while Keep Each Line in the Ledger is ticked
	"nexlify_add_column.bundle.js",
]
app_include_css = ["nexlify_themes.bundle.css", "nexlify_reports.bundle.css", "nexlify_report_view.bundle.css", "nexlify_focus_mode.bundle.css"]

doctype_js = {
}

extend_bootinfo = [
	"nexlify_core.nexlify_core.utils.boot.extend_bootinfo",
	"nexlify_core.raven_float.extend_boot",
	"nexlify_core.nexlify_core.active_company.extend_bootinfo",
]

# The apps screen: its icons, their order and a dock for each department, from Nexlify Apps Screen Settings
boot_session = "nexlify_core.nexlify_core.apps_screen.boot_session"

# ---------------------------------------------------------------------------
# Home Page Rule: server-side landing and desktop guard
# ---------------------------------------------------------------------------

# Sets where the login response sends the user
on_session_creation = [
	"nexlify_core.nexlify_core.utils.home.on_session_creation",
	# runs second: sends the login to the company picker, then on to the home route
	"nexlify_core.nexlify_core.active_company.on_session_creation",
]

# Redirects /desk (and /app, /apps) for users whose rule denies desktop access
before_request = [
	# runs first: no company in the session means the picker, before any home redirect
	"nexlify_core.nexlify_core.active_company.before_request",
	"nexlify_core.nexlify_core.utils.home.before_request",
]

# ---------------------------------------------------------------------------
# Document events
# ---------------------------------------------------------------------------

doc_events = {
	"Number Card": {
		"before_save": "nexlify_core.dashboard_filter_injector.on_number_card_save",
	},
	"Dashboard Chart": {
		"before_save": "nexlify_core.dashboard_filter_injector.on_dashboard_chart_save",
	},
	"Nexlify Dashboard Filter": {
		"on_update": "nexlify_core.dashboard_filter_injector.on_dashboard_filter_config_save",
	},
	# Themes: a new user starts with the site's mode (light, dark) and dock
	"User": {
		"before_insert": "nexlify_core.nexlify_core.themes.give_new_user",
		"after_insert": "nexlify_core.nexlify_core.themes.remember_given",
	},
	# Keep Each Line in the Ledger: a line's row gets the line's words when saved; each invoice posted is
	# checked, and the site is told when it stops working
	"GL Entry": {"before_insert": "nexlify_core.overrides.ledger_lines.put_line_words"},
	"Sales Invoice": {"on_submit": "nexlify_core.overrides.ledger_lines.check_posted"},
	"Purchase Invoice": {"on_submit": "nexlify_core.overrides.ledger_lines.check_posted"},
}

after_migrate = [
	"nexlify_core.dashboard_filter_injector.run_after_migrate",
	"nexlify_core.overrides.ledger_lines.make_setting_field",
]

# Accounts Settings > Keep Each Line in the Ledger: ERPNext calls this for every General Ledger row it
# builds, of any document (any app's); a row made from a line keeps that line's own row.
update_gl_dict_with_app_based_fields = ["nexlify_core.overrides.ledger_lines.tag_row"]

# ---------------------------------------------------------------------------
# Restrict To Owner (merged from nexlify_access)
# ---------------------------------------------------------------------------

# Frappe calls every method listed under "*": a False from any of them denies,
# and query conditions are joined with AND.
has_permission = {
	"*": [
		"nexlify_core.nexlify_core.visibility_permissions.has_visibility_permission",
		"nexlify_core.nexlify_core.active_company.has_permission",
	],
	# Nexlify Report Layout: own layouts and public ones only
	"Nexlify Report Layout": "nexlify_core.nexlify_core.report_layouts.layout_has_permission",
}

permission_query_conditions = {
	"*": [
		"nexlify_core.nexlify_core.visibility_permissions.visibility_query_conditions",
		"nexlify_core.nexlify_core.active_company.query_conditions",
	],
	"Nexlify Report Layout": "nexlify_core.nexlify_core.report_layouts.layout_query_conditions",
}

# Active Company: force the Company filter of query reports to the session's company
override_whitelisted_methods = {
	"frappe.desk.query_report.run": "nexlify_core.nexlify_core.active_company.run_report",
	# Keep Each Line in the Ledger: the document line columns of Add Column filled in the export (then Active Company's)
	"frappe.desk.query_report.export_query": "nexlify_core.overrides.line_columns_export.export_report",
	# Global Search finding part of a word too, when Nexlify Core Settings > Search Inside Words is ticked
	"frappe.utils.global_search.search": "nexlify_core.nexlify_core.global_search.search",
}

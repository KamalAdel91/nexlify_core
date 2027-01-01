"""The Nexlify themes: a look for the desk, chosen by each user from Frappe's Switch Theme.

A theme is a *business* theme (a bookkeeping app's desk: dark sidebar, white pages, one accent), a
*style* (the desk re-colored: paper, cards, buttons, the Kanban) or a *scene* (an accent, a sky and
a drawing over Frappe's own surfaces), each in a light and a dark version. The
user's choice is kept as their default `nexlify_theme`, so it follows them to every device. A user
with no choice gets the site's default (Nexlify Theme Settings > Default Theme, else `DEFAULT`);
"frappe" is Frappe's original look, chosen on purpose, and the `COLORED` ones are that look with an
accent, a sidebar color, or both: the user's own, or the site's (Default Accent, Default Sidebar).
The same settings turn the themes off for the whole site. The themes themselves are in
public/js/nexlify_themes.bundle.js and public/css/nexlify_themes.bundle.css.
"""

import re

import frappe
from frappe import _

BUSINESS = ("ledger", "slate", "indigo", "teal", "ember", "mono", "custom")
STYLES = ("warm", "rose", "ocean", "prism", "sage", "mint", "linen", "mist")
SCENES = ("sakura", "candy", "lavender", "nile", "sahel", "desert", "ramadan", "forest", "aurora", "night")
NONE = "frappe"
COLORED = ("frappe_color", "frappe_sidebar", "frappe_color_sidebar")
DEFAULT = "ledger"
THEMES = BUSINESS + STYLES + SCENES + (NONE,) + COLORED


def boot_settings():
	"""What the desk needs to know before it draws: are the themes on, and the site's default."""
	settings = frappe.get_cached_doc("Nexlify Theme Settings")
	# settings never saved have no value: the themes stay off
	enabled = settings.get("enabled")
	default = settings.get("default_theme") or DEFAULT
	dock_labels = settings.get("dock_labels")
	layout = settings.get("default_layout")
	# the site's colors show on Frappe's look and on Custom only
	takes_colors = default in (NONE, "custom")
	accent = settings.get("default_accent") if takes_colors else None
	sidebar = settings.get("default_sidebar") if takes_colors else None
	if default == NONE:
		default = "_".join([NONE, *(["color"] if accent else []), *(["sidebar"] if sidebar else [])])
	return {
		"enabled": int(enabled or 0),
		"default": default if default in THEMES else DEFAULT,
		"accent": accent,
		"sidebar": sidebar,
		"dock_labels": int(dock_labels or 0),
		"sidebar_labels": int(settings.get("sidebar_labels") or 0),
		"pane": (settings.get("default_pane") or "Dark").lower(),
		# None while the site has not chosen: the browser keeps what it has
		"full_width": layout == "Full Width" if layout else None,
	}


@frappe.whitelist()
def set_theme(theme: str | None = None):
	"""Keep `theme` as the user's Nexlify theme; empty or "frappe" is Frappe's original look."""
	theme = theme or NONE
	if theme not in THEMES:
		frappe.throw(_("There is no Nexlify theme called {0}.").format(theme))
	frappe.defaults.set_user_default("nexlify_theme", theme)
	return theme


HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


def check_color(color):
	if not HEX_COLOR.match(color or ""):
		frappe.throw(_("{0} is not a color like #1a2b3c.").format(color))
	return color.lower()


@frappe.whitelist()
def set_theme_colors(accent: str, sidebar: str):
	"""Keep the user's own accent and sidebar colors, for the Custom business theme and Frappe's look in a color."""
	accent, sidebar = check_color(accent), check_color(sidebar)
	frappe.defaults.set_user_default("nexlify_accent", accent)
	frappe.defaults.set_user_default("nexlify_sidebar", sidebar)
	return {"accent": accent, "sidebar": sidebar}


PANES = ("dark", "light")


@frappe.whitelist()
def set_theme_pane(pane: str):
	"""Keep the user's sidebar pane for the business themes: the theme's dark one, or a light one."""
	if pane not in PANES:
		frappe.throw(_("The pane is dark or light, not {0}.").format(pane))
	frappe.defaults.set_user_default("nexlify_pane", pane)
	return pane


# Frappe keeps these on the User, filled with its own default from the start, so the value alone does
# not say whether the user picked it. What the site gave a user is kept as their default under `given`;
# a user whose value is no longer that has picked their own.
USER_CHOICES = (
	frappe._dict(setting="default_mode", field="desk_theme", given="nexlify_given_mode", original="Light"),
	frappe._dict(setting="default_dock", field="dock_mode", given="nexlify_given_dock", original="Pinned"),
)


def give_site_choices(settings):
	"""Put the site's mode and dock on every user who has not picked their own."""
	for choice in USER_CHOICES:
		value = settings.get(choice.setting)
		if not value:
			continue
		given = dict(
			frappe.get_all(
				"DefaultValue", filters={"defkey": choice.given}, fields=["parent", "defvalue"], as_list=True
			)
		)
		users = frappe.get_all("User", fields=["name", choice.field])
		followers = [
			user.name
			for user in users
			if user[choice.field] != value
			and (user[choice.field] or choice.original) == given.get(user.name, choice.original)
		]
		if not followers:
			continue
		frappe.db.set_value("User", {"name": ("in", followers)}, choice.field, value, update_modified=False)
		for user in followers:
			frappe.defaults.set_user_default(choice.given, value, user)


def give_new_user(doc, method=None):
	"""A new user starts with the site's mode and dock, unless they were made with another."""
	settings = frappe.get_cached_doc("Nexlify Theme Settings")
	for choice in USER_CHOICES:
		value = settings.get(choice.setting)
		if value and (doc.get(choice.field) or choice.original) == choice.original:
			doc.set(choice.field, value)


def remember_given(doc, method=None):
	"""Keep what a new user was given, to know later whether they changed it."""
	settings = frappe.get_cached_doc("Nexlify Theme Settings")
	for choice in USER_CHOICES:
		value = settings.get(choice.setting)
		if value and value != choice.original and doc.get(choice.field) == value:
			frappe.defaults.set_user_default(choice.given, value, doc.name)

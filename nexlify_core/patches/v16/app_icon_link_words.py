import frappe


def execute():
	"""Each icon made before Link Word gets the word of its name."""
	for name in frappe.get_all("Nexlify App Icon", filters={"link_word": ["is", "not set"]}, pluck="name"):
		icon = frappe.get_doc("Nexlify App Icon", name)
		icon.set_link_word()
		icon.db_set("link_word", icon.link_word)
	frappe.clear_cache()

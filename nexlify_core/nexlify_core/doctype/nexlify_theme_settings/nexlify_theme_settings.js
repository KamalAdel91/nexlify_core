// A color picked here does what it does in Switch Theme: it goes with Frappe's look and with Custom, and any
// other theme becomes Custom. A theme or a pane that does not show a color clears it.
const takes_colors = (frm) => ["frappe", "custom"].includes(frm.doc.default_theme);

frappe.ui.form.on("Nexlify Theme Settings", {
	default_accent(frm) {
		if (frm.doc.default_accent && !takes_colors(frm)) frm.set_value("default_theme", "custom");
	},

	default_sidebar(frm) {
		if (!frm.doc.default_sidebar) return;
		const light = frm.doc.default_theme !== "frappe" && frm.doc.default_pane === "Light";
		if (!takes_colors(frm)) frm.set_value("default_theme", "custom");
		if (light) frm.set_value("default_pane", "Dark");
	},

	default_theme(frm) {
		if (!takes_colors(frm)) frm.set_value({ default_accent: "", default_sidebar: "" });
	},

	default_pane(frm) {
		if (frm.doc.default_theme === "custom" && frm.doc.default_pane === "Light") frm.set_value("default_sidebar", "");
	},
});

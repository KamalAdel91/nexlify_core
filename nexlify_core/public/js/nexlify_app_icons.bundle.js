// The desk side of the App Icons (nexlify_core/apps_screen.py).
//
// 1. One workspace may be in many icons, and Frappe answers with the first icon that has it: the icon on screen answers.
// 2. Frappe opens an icon's sidebar as /desk/stock-selling/customer; the address bar shows /desk/stock/selling/customer.
//    Frappe never works with the shown form: links in it are turned back before Frappe reads them. If an update of Frappe
//    reads the address in a new way, the check in `show` fails and the address stays in Frappe's own form.
(() => {
	const links = frappe.boot.icon_links;
	if (!links) return;

	const router = frappe.router;
	const sidebar = frappe.ui.Sidebar?.prototype;
	const sidebars = () => frappe.boot.module_sidebars || {};

	function override(object, method, make) {
		const original = object?.[method];
		if (original) object[method] = make(original);
	}

	class ShownAddress {
		constructor() {
			this.names = {};
			for (const [name, link] of Object.entries(links)) {
				this.names[link] = name;
				if (!link.includes("/")) this.names[`${link}/${link}`] = name;
			}
			this.working = true;
			// the shown path on screen, and Frappe's own path for it
			this.last = null;
		}

		start() {
			// before Frappe reads the address: an opened, refreshed or typed link
			this.write(this.icon_home(window.location.pathname) || this.read(window.location.pathname));
			document.addEventListener("click", (event) => this.turn_back(event.target.closest?.("a[href]")), true);

			const me = this;
			override(router, "strip_prefix", (original) => function (path) {
				return original.call(this, path === window.location.pathname ? me.read(path) : path);
			});
			override(sidebar, "find_active_item", (original) => function (...args) {
				return me.in_own_form(() => original.apply(this, args));
			});
			// after all that Frappe does on a new page
			router.on("change", () => setTimeout(() => this.show()));
		}

		// Frappe's own path for a shown one; any other path as it is
		read(path) {
			const saved = [this.last, window.history.state?.icon_link].find((link) => link?.shown === path);
			if (saved && path === window.location.pathname) return saved.own;

			const words = path.split("/").slice(2);
			if (!path.startsWith("/desk/") || !words[0]) return path;
			if (links[words[0]]) return this.join(words[0], words.slice(1));
			// a word alone is a page of Frappe's
			if (!words[1]) return path;
			const both = this.names[`${words[0]}/${words[1]}`];
			if (both) return this.join(both, words.slice(2));
			const one = this.names[words[0]];
			return one ? this.join(one, words.slice(1)) : path;
		}

		// an address that is an icon's word only: the icon's first page, unless a document or a page has the word
		icon_home(path) {
			const [word, more] = path.split("/").slice(2);
			const taken = [...(frappe.boot.user?.can_read || []), ...Object.keys(frappe.boot.page_info || {})];
			if (!word || more || taken.some((name) => router.slug(name) === word)) return null;
			const name = Object.keys(sidebars()).find((name) => links[name]?.split("/")[0] === word);
			return name && this.join(name, []);
		}

		// a link that stops at the sidebar opens its page; a user without the icon gets the page where they have it
		join(name, rest) {
			if (!rest.filter(Boolean).length) {
				const home = sidebars()[name]?.items?.find((item) => ["Workspace", "Page", "DocType"].includes(item.link_type));
				rest = [home ? encodeURIComponent(router.slug(home.link_to)) : links[name].split("/").pop()];
			}
			return ["/desk", ...(sidebars()[name] ? [name] : []), ...rest].join("/");
		}

		// the path to show for Frappe's own; a sidebar's page with the sidebar's name is not said twice
		shown(path) {
			const [name, ...rest] = path.split("/").slice(2);
			const link = path.startsWith("/desk/") && links[name];
			if (!link || !rest.length) return path;
			const same = rest.length === 1 && rest[0] === link.split("/").pop();
			return ["/desk", link, ...(same ? [] : rest)].join("/");
		}

		show() {
			const own = window.location.pathname;
			const shown = this.shown(own);
			if (!this.working || shown === own) return;
			const answers = () => JSON.stringify([router.path_on_screen(), router.get_sub_path()]);
			try {
				const before = answers();
				this.last = { shown, own };
				this.write(shown, { icon_link: this.last });
				if (answers() === before) return;
			} catch (e) {
				console.warn("App Icons: the address stays in Frappe's own form", e);
			}
			this.working = false;
			this.last = null;
			this.write(own);
		}

		// the page in the browser's history remembers Frappe's own path for the shown one
		write(path, state = null) {
			const { pathname, search, hash } = window.location;
			if (path !== pathname) window.history.replaceState(state, "", path + search + hash);
		}

		in_own_form(work) {
			const [shown, state] = [window.location.pathname, window.history.state];
			this.write(this.read(shown), state);
			try {
				return work();
			} finally {
				this.write(shown, state);
			}
		}

		turn_back(link) {
			if (!link || link.host !== window.location.host) return;
			const own = this.read(link.pathname);
			if (own !== link.pathname) link.pathname = own;
		}
	}

	// the same sidebar, in the icon on screen
	function in_this_icon(bar, name) {
		const origin = sidebars()[name]?.copy_of;
		if (!origin) return name;
		const here = sidebars()[router.current_shell || bar.current_module]?.app;
		return Object.values(sidebars()).find((copy) => copy.copy_of === origin && copy.app === here)?.name || name;
	}

	for (const method of ["module_for_workspace", "canonical_shell_for"]) {
		override(sidebar, method, (original) => function (...args) {
			return in_this_icon(this, original.apply(this, args));
		});
	}

	new ShownAddress().start();
})();

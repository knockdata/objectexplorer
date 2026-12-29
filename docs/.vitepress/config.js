import { readdirSync, readFileSync, writeFileSync } from "node:fs"
import path from "node:path"
import { fileURLToPath, URL } from "node:url"
import { defineConfig } from "vitepress"
import { devServer } from "./devServer.js"

// Where the built site is rooted. objectexplorer.com serves it at the domain root, which is the
// default; GitHub Pages serves the same build under /objectexplorer/, and sets DOCS_BASE to say
// so. Everything VitePress generates — assets, links, the logo — is prefixed with this.
const base = process.env.DOCS_BASE ?? "/"

// The site this build is for: objectexplorer.com, or cn.objectexplorer.com (mainland China's, served
// from Hong Kong; foldone's tools/deploy-landing.sh builds once per host, SITE saying which). A page
// of one never sends its visitor to the other (1108-3): every "https://objectexplorer.com" written in
// the site's sources (pages, components, data) is this one, by ownSite below, so a link is written
// once, as objectexplorer.com's. The GitHub Pages copy names objectexplorer.com.
const homeSite = "https://objectexplorer.com"
const site = process.env.SITE ?? homeSite

// every source file read with our address made this build's: links, canonical addresses, the app's
const ownSite = {
	name: "own-site",
	enforce: "pre",
	transform(code, id) {
		if (site !== homeSite && /\.(md|vue|js)$/.test(id.split("?")[0]) && !id.includes("node_modules") && code.includes(homeSite)) {
			return code.replaceAll(homeSite, site)
		}
		else {
			return undefined
		}
	},
}

// the public folder's text files (robots.txt, .well-known/security.txt) are copied, not read by Vite:
// their address is made this build's once the build is written
function ownSiteInCopies(outDir) {
	if (site !== homeSite) {
		for (const entry of readdirSync(outDir, { recursive: true, withFileTypes: true })) {
			if (entry.isFile() && entry.name.endsWith(".txt")) {
				const file = path.join(entry.parentPath, entry.name)
				writeFileSync(file, readFileSync(file, "utf8").replaceAll(homeSite, site))
			}
		}
	}
}
const defaultDescription = "The VS Code for cloud storage. Every byte stays on your machine."

// Who publishes the site, in the form search engines and URL classifiers read: a company with a
// registration number, not an anonymous domain.
const organization = JSON.stringify({
	"@context": "https://schema.org",
	"@type": "Organization",
	name: "Knock Data AB",
	legalName: "Knock Data AB",
	url: site,
	logo: `${site}/img/favicon.png`,
	email: "rockie@knockdata.com",
	vatID: "SE559229186701",
	identifier: { "@type": "PropertyValue", propertyID: "Swedish organization number", value: "559229-1867" },
	address: { "@type": "PostalAddress", addressCountry: "SE" },
	sameAs: ["https://github.com/knockdata/objectexplorer", "https://www.npmjs.com/package/@knockdata/objectexplorer"],
})

// Which kind of machine is looking, written onto <html data-platform> before the first paint, so
// a phone never sees a download grid that then swaps for a share button. The width decides the
// layout; this decides whether an installer is any use. iPadOS says "Macintosh" exactly like a
// Mac does, so a touch screen is what gives it away. ES5, because it runs before anything else.
const platformScript = `(function () {
	var agent = navigator.userAgent;
	var platform = "unknown";
	if (/iPhone|iPad|iPod|Android/i.test(agent) || (/Macintosh/.test(agent) && navigator.maxTouchPoints > 1)) {
		platform = "mobile";
	}
	else if (/CrOS/.test(agent)) {
		platform = "unknown";
	}
	else if (/Macintosh/.test(agent)) {
		platform = "mac";
	}
	else if (/Windows/.test(agent)) {
		platform = "windows";
	}
	else if (/Linux|X11/.test(agent)) {
		platform = "linux";
	}
	document.documentElement.dataset.platform = platform;
	// Which processor, for the package the download card lights up. Every Mac browser says "Intel Mac
	// OS X" in its user agent, an Apple silicon one too, so the agent cannot tell; until something
	// better answers, a Mac is taken for Apple silicon and every other computer for x64. Chrome and
	// Edge answer through userAgentData ("x86" or "arm") a moment later; Safari and Firefox keep the
	// guess.
	document.documentElement.dataset.architecture = platform === "mac" ? "arm" : "x86";
	if (navigator.userAgentData && navigator.userAgentData.getHighEntropyValues) {
		navigator.userAgentData.getHighEntropyValues(["architecture"]).then(function (answer) {
			if (answer.architecture === "x86" || answer.architecture === "arm") {
				document.documentElement.dataset.architecture = answer.architecture;
			}
		}, function () {});
	}
})()`

// A story's page title is its question and its subtitle together: the question says what the page
// is about, the subtitle is the reason anyone opens it. Every other page keeps its own title.
function pageTitle(frontmatter) {
	if (frontmatter.subtitle) {
		return `${frontmatter.title} ${frontmatter.subtitle}`
	}
	else {
		return frontmatter.title
	}
}

// The whole site — the landing page and the documentation are one thing, served at
// objectexplorer.com by the front door in rock2/server, with the app itself at /app on the same
// origin. Dark is the default: the app is dark, and every screenshot here was taken in it.
export default defineConfig({
	base,
	title: "ObjectExplorer",
	description: "Browse, preview, query and search S3 and S3 compatible storage, GCS, Azure Blob, OneLake, Google Drive, Dropbox, OneDrive, Box, FTP and SFTP servers and local folders in one window",
	// force-dark, not "dark": "dark" is only the starting value, so a reader whose browser remembers
	// light walks from the landing — which is dark whatever the setting — into a white page. The app
	// is dark, every screenshot here was taken in it, and the site is one surface.
	appearance: "force-dark",
	cleanUrls: true,
	// The landing in each language (theme/language/language.js): / English, /chinese/ Simplified Chinese.
	// The documentation is English only, so the Chinese locale is the landing alone.
	locales: {
		root: { label: "English", lang: "en" },
		chinese: { label: "简体中文", lang: "zh-Hans", link: "/chinese/" },
	},
	lastUpdated: true,
	head: [
		// the favicon, by the colour scheme the tab bar is drawn in: on a dark one the mark alone, on a
		// light one the filled tile the bare mark would fade into
		["link", { rel: "icon", type: "image/png", href: `${base}img/favicon.png`, media: "(prefers-color-scheme: light)" }],
		["link", { rel: "icon", type: "image/png", href: `${base}img/64.png`, media: "(prefers-color-scheme: dark)" }],
		// Safari's one-colour icon: the mark alone, as a shape, painted in the colour given
		["link", { rel: "mask-icon", href: `${base}safari-pinned-tab.svg`, color: "#20E298" }],
		["script", {}, platformScript],
		["script", { type: "application/ld+json" }, organization],
	],
	// a story is an article: no sidebar and no outline beside it, and no documentation page as its
	// previous or next — StoryFooter links the stories either side of it
	buildEnd(siteConfig) {
		ownSiteInCopies(siteConfig.outDir)
	},
	transformPageData(pageData) {
		if (pageData.relativePath.startsWith("story/")) {
			pageData.frontmatter.sidebar = false
			pageData.frontmatter.aside = false
			pageData.frontmatter.prev = false
			pageData.frontmatter.next = false
			pageData.title = pageTitle(pageData.frontmatter)
		}
	},
	// Open Graph and a canonical link on every page, from its own frontmatter, so a story shared on
	// LinkedIn, X or Slack previews with its own question, answer and picture rather than the site's.
	transformHead({ pageData }) {
		const { frontmatter, relativePath } = pageData
		const pagePath = relativePath.replace(/index\.md$/, "").replace(/\.md$/, "")
		const pageUrl = `${site}/${pagePath}`
		const isStory = relativePath.startsWith("story/") && relativePath !== "story/index.md"
		const title = [pageTitle(frontmatter), pageData.title, "ObjectExplorer"].find(Boolean)
		const description = frontmatter.description ?? defaultDescription
		const image = `${site}${frontmatter.poster ?? "/screenshot/hero.png"}`
		// the landing names its other languages, so a search engine shows a visitor the one they read
		const isLanding = relativePath === "index.md" || relativePath === "chinese/index.md"
		const alternates = [
			["link", { rel: "alternate", hreflang: "en", href: `${site}/` }],
			["link", { rel: "alternate", hreflang: "zh-Hans", href: `${site}/chinese/` }],
			["link", { rel: "alternate", hreflang: "x-default", href: `${site}/` }],
		]
		return [
			...(isLanding ? alternates : []),
			["link", { rel: "canonical", href: pageUrl }],
			["meta", { property: "og:type", content: isStory ? "article" : "website" }],
			["meta", { property: "og:title", content: title }],
			["meta", { property: "og:description", content: description }],
			["meta", { property: "og:image", content: image }],
			["meta", { property: "og:url", content: pageUrl }],
			["meta", { name: "twitter:card", content: "summary_large_image" }],
		]
	},
	// the partner page (partner.md) is for the owner alone: out of the sitemap, as out of the
	// navigation, and its own head says noindex
	sitemap: {
		hostname: site,
		transformItems(items) {
			return items.filter(item => item.url !== "partner")
		},
	},
	// Every page wears the landing's header and footer: VitePress's own VPNav and VPFooter are swapped
	// for ThemeNav and ThemeFooter, the override VitePress documents for its internal components. Its
	// outline item is swapped too, for ThemeOutlineItem, which lays a release out as version and date.
	vite: {
		plugins: [ownSite, devServer()],
		// The app the docs frame: the live one unless APP_URL says otherwise, so a change can be
		// tried against a local app before it ships — APP_URL=http://localhost:3034/ npm run docs:dev
		define: {
			__APP_URL__: JSON.stringify(process.env.APP_URL ?? `${site}/app/`),
		},
		resolve: {
			alias: [
				{ find: /^.*\/VPNav\.vue$/, replacement: fileURLToPath(new URL("./theme/ThemeNav.vue", import.meta.url)) },
				{ find: /^.*\/VPFooter\.vue$/, replacement: fileURLToPath(new URL("./theme/ThemeFooter.vue", import.meta.url)) },
				{ find: /^.*\/VPDocOutlineItem\.vue$/, replacement: fileURLToPath(new URL("./theme/ThemeOutlineItem.vue", import.meta.url)) },
			],
		},
	},
	themeConfig: {
		sidebar: [
			{
				text: "Introduction",
				items: [
					{ text: "What is ObjectExplorer?", link: "/what-is-objectexplorer" },
					{ text: "Why ObjectExplorer?", link: "/why-objectexplorer" },
					{ text: "How it works", link: "/architecture" },
					{ text: "Getting started", link: "/getting-started" },
					{ text: "Your data stays here", link: "/privacy" },
				],
			},

			{
				text: "Explore",
				collapsed: false,
				items: [
					{ text: "The tree and the list", link: "/explore/tree" },
					{ text: "Where the storage went", link: "/explore/usage" },
					{ text: "Optimize", link: "/explore/optimize" },
					{ text: "The cache", link: "/explore/cache" },
					{ text: "Previewing an object", link: "/explore/preview" },
					{ text: "Editing text", link: "/explore/edit" },
					{ text: "Measuring", link: "/explore/measure" },
					{ text: "Column summaries", link: "/explore/column-summary" },
					{ text: "Search", link: "/explore/search" },
					{ text: "Hex", link: "/explore/hex" },
					{ text: "Archives", link: "/explore/archives" },
					{ text: "Download and convert", link: "/explore/download" },
					{ text: "Anonymized copies", link: "/explore/anonymize" },
					{ text: "Copy, move, rename, delete", link: "/explore/file-management" },
					{ text: "Sharing a table", link: "/explore/share" },
					{ text: "The Browser", link: "/explore/browser" },
					{ text: "Heroes", link: "/explore/heroes" },
					{ text: "A shell in a pane", link: "/explore/shell" },
					{ text: "Code duplication", link: "/explore/duplication" },
				],
			},
			{
				text: "Analyze",
				collapsed: false,
				items: [
					{ text: "The notebook", link: "/analyze/notebook" },
					{ text: "SQL", link: "/analyze/sql" },
					{ text: "Python", link: "/analyze/python" },
					{ text: "Node.js and Java cells", link: "/analyze/kernels" },
					{ text: "Charts", link: "/analyze/charts" },
					{ text: "Models", link: "/analyze/model" },
					{ text: "Data lake tables", link: "/analyze/lake" },
					{ text: "Apache Spark", link: "/analyze/spark" },
					{ text: "Python package", link: "/analyze/python-package" },
					{ text: "Airflow and dbt pipelines", link: "/analyze/pipelines" },
					{ text: "Cloud Logging", link: "/analyze/logging" },
					{ text: "Writing", link: "/analyze/writing" },
				],
			},
			{
				text: "Agents",
				collapsed: false,
				items: [
					{ text: "ObjectExplorer for agents", link: "/agents/" },
					{ text: "Connecting an agent", link: "/agents/connect" },
					{ text: "PII rules", link: "/agents/pii" },
					{ text: "Sessions, replay and audit", link: "/agents/sessions" },
					{ text: "Ask an agent", link: "/agents/ask" },
					{ text: "Translate and QLingo", link: "/agents/translate" },
					{ text: "Better voices for QLingo", link: "/agents/qlingo-voices" },
				],
			},
			{
				text: "Formats",
				collapsed: true,
				items: [
					{ text: "Every format", link: "/formats/" },
					{ text: "Tabular", link: "/formats/tabular" },
					{ text: "Statistics", link: "/formats/statistics" },
					{ text: "Science and machine learning", link: "/formats/science" },
					{ text: "Lab and life science", link: "/formats/lab" },
					{ text: "Medical and health", link: "/formats/medical" },
					{ text: "Records and finance", link: "/formats/records" },
					{ text: "Packet captures", link: "/formats/network" },
					{ text: "Databases", link: "/formats/databases" },
					{ text: "Documents", link: "/formats/documents" },
					{ text: "Mail, chats and personal files", link: "/formats/mail" },
					{ text: "Power BI", link: "/formats/powerbi" },
					{ text: "The PDF reader", link: "/formats/pdf" },
					{ text: "Text, code and notebooks", link: "/formats/text" },
					{ text: "Slide decks", link: "/formats/slides" },
					{ text: "Drawings and diagrams", link: "/formats/diagrams" },
					{ text: "Maps", link: "/formats/maps" },
					{ text: "Images", link: "/formats/images" },
					{ text: "Audio and video", link: "/formats/media" },
					{ text: "Music scores and playlists", link: "/formats/music" },
					{ text: "Fonts", link: "/formats/fonts" },
					{ text: "Ebooks", link: "/formats/ebooks" },
					{ text: "Sprite sheets", link: "/formats/sprite-sheets" },
					{ text: "CAD", link: "/formats/cad" },
					{ text: "Circuit boards and schematics", link: "/formats/circuit-boards" },
					{ text: "3D models", link: "/formats/models" },
					{ text: "Point clouds and G-code", link: "/formats/points" },
					{ text: "Textures", link: "/formats/textures" },
					{ text: "Shaders", link: "/formats/shaders" },
					{ text: "Apple files", link: "/formats/apple" },
					{ text: "Certificates and keys", link: "/formats/certificates" },
					{ text: "Programs and libraries", link: "/formats/programs" },
					{ text: "Disk images and packages", link: "/formats/disks" },
					{ text: "Anki decks", link: "/formats/anki" },
					{ text: "Flame graphs", link: "/formats/flame-graphs" },
				],
			}, {
				text: "Provider",
				collapsed: true,
				items: [
					{ text: "Connecting storage", link: "/storage/connect" },
					{ text: "Amazon S3", link: "/storage/s3" },
					{ text: "Google Cloud Storage", link: "/storage/gcs" },
					{ text: "BigQuery", link: "/storage/bigquery" },
					{ text: "Azure Blob Storage", link: "/storage/azure" },
					{ text: "Microsoft OneLake", link: "/storage/onelake" },
					{ text: "S3 compatible providers", link: "/storage/s3-compatible" },
					{ text: "Local folders", link: "/storage/local" },
					{ text: "The Photos library", link: "/storage/photos" },
					{ text: "Google Drive", link: "/storage/gdrive" },
					{ text: "Dropbox", link: "/storage/dropbox" },
					{ text: "OneDrive and SharePoint", link: "/storage/onedrive" },
					{ text: "Box", link: "/storage/box" },
					{ text: "FTP, FTPS and SFTP", link: "/storage/ftp" },
				],
			},
			{
				text: "Self hosting",
				collapsed: true,
				items: [
					{ text: "Running your own server", link: "/self-hosting/" },
					{ text: "Domain and certificate", link: "/self-hosting/domain-and-certificate" },
					{ text: "Sign-in with OIDC", link: "/self-hosting/sign-in-oidc" },
					{ text: "Sign-in with SAML", link: "/self-hosting/sign-in-saml" },
				],
			},
			{
				text: "Reference",
				collapsed: true,
				items: [
					{ text: "Keyboard shortcuts", link: "/reference/shortcuts" },
					{ text: "Dragging things in and around", link: "/reference/drag-drop" },
					{ text: "Moving around a view", link: "/reference/view-controls" },
					{ text: "The Tools panel", link: "/reference/tools" },
					{ text: "Where your data lives", link: "/reference/data-locations" },
					{ text: "Updating", link: "/reference/updating" },
					{ text: "Command line", link: "/reference/command-line" },
					{ text: "Finder and file managers", link: "/reference/os-integration" },
					{ text: "Instant mode", link: "/reference/instant-mode" },
					{ text: "Where a file is parsed", link: "/reference/where-files-are-parsed" },
					{ text: "Recording a session", link: "/reference/session-recording" },
					{ text: "The tour and what is new", link: "/reference/tour" },
					{ text: "Where the usage numbers come from", link: "/reference/usage-data" },
					{ text: "The MCP rule file", link: "/reference/mcp-rules" },
					{ text: "The MCP endpoint", link: "/reference/mcp-protocol" },
					{ text: "Troubleshooting", link: "/reference/troubleshooting" },
				],
			},
		],
		search: {
			provider: "local",
		},
		editLink: {
			pattern: "https://github.com/knockdata/objectexplorer/edit/main/docs/:path",
			text: "Edit this page on GitHub",
		},
	},
})

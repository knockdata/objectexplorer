<script setup>
import { withBase } from "vitepress"
import { VPNavBarSearch } from "vitepress/theme"
import { onMounted, onUnmounted, ref, watch } from "vue"
import { headerLinks, linkOf } from "../data/siteLinks.js"
import { chooseLanguage, LANGUAGES, useLanguage } from "../language/language.js"
import { attachGlass, detachGlass } from "../glass/glass.js"
import SiteMenu from "./SiteMenu.vue"

// Every page wears this header. "Open App" is a plain link that leaves the site for the app, so the
// address bar is the app's own from then on and follows every tab it opens. The landing passes the
// `?open=` it was given along with it.
defineProps({
	appLink: { type: String, default: "https://objectexplorer.com/app/" },
})

// On a phone the header's links, its app action and the footer fold into one menu (SiteMenu). While it is open the
// page under it stays put (the class on <html>); Escape or following a link closes it.
const menuOpen = ref(false)
const { current, translate, landing } = useLanguage()

// the switch to the other language's landing; choosing it is kept, as the app keeps its own
function otherLanguage() {
	return LANGUAGES.find(language => language.name !== current().name)
}
const header = ref()
let searchButton = undefined

function toggleMenu() {
	menuOpen.value = menuOpen.value === false
}

function closeMenu() {
	menuOpen.value = false
}

function closeOnEscape(event) {
	if (event.key === "Escape") {
		closeMenu()
	}
}

watch(menuOpen, function (open) {
	document.documentElement.classList.toggle("site-menu-open", open)
})

// VitePress's search button is its own component, so its glass is added here rather than by v-glass
onMounted(function () {
	window.addEventListener("keydown", closeOnEscape)
	searchButton = header.value.querySelector(".DocSearch-Button")
	attachGlass(searchButton, "clear")
})

onUnmounted(function () {
	window.removeEventListener("keydown", closeOnEscape)
	detachGlass(searchButton)
	document.documentElement.classList.remove("site-menu-open")
})
</script>

<template>
	<header ref="header" class="landing-nav">
		<div class="landing-nav-inner">
			<a class="landing-nav-mark" :href="landing()">
				<img :src="withBase('/img/64.png')" alt="" width="24" height="24">
				ObjectExplorer
			</a>
			<VPNavBarSearch />
			<nav class="landing-nav-links" :aria-label="translate('Site')">
				<a v-for="headerLink in headerLinks" :key="headerLink.name" :href="linkOf(headerLink.link)">{{ translate(headerLink.name) }}</a>
			</nav>
			<a class="landing-nav-language" :href="withBase(otherLanguage().landing)" :lang="otherLanguage().code" target="_self" @click="chooseLanguage(otherLanguage().name)">{{ otherLanguage().title }}</a>
			<!-- target: VitePress's router leaves a link with one alone, so this is a real page load -->
			<a v-glass="'clear'" class="landing-nav-action landing-nav-secondary" :href="appLink" target="_self">{{ translate("Open App") }}</a>
			<a v-glass="'clear'" class="landing-nav-action landing-nav-primary desktop-only" :href="withBase('/download')">{{ translate("Download") }}</a>
			<button class="landing-nav-menu-button" type="button" aria-controls="site-menu" :aria-expanded="menuOpen" :aria-label="translate('Menu')" @click="toggleMenu">
				<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
					<path v-if="menuOpen" d="M6 6l12 12M18 6 6 18" />
					<path v-else d="M4 7h16M4 12h16M4 17h16" />
				</svg>
			</button>
		</div>
		<SiteMenu v-if="menuOpen" :app-link="appLink" @close="closeMenu" />
	</header>
</template>

<style>
/* the landing's type and colour sit on the header itself, so it looks the same on a documentation page */
.landing-nav {
	-webkit-backdrop-filter: blur(14px) saturate(120%);
	-webkit-font-smoothing: antialiased;
	backdrop-filter: blur(14px) saturate(120%);
	background: linear-gradient(180deg, rgba(10, 12, 14, 0.99), rgba(10, 12, 14, 0.96));
	border-bottom: 1px solid var(--rule-soft);
	color: var(--chalk);
	font-family: var(--landing-font);
	font-size: 17px;
	line-height: 1.55;
	position: sticky;
	top: 0;
	z-index: 5;
}

.landing-nav a {
	color: inherit;
	text-decoration: none;
}

.landing-nav-inner {
	align-items: center;
	display: flex;
	flex-wrap: wrap;
	gap: 8px clamp(14px, 3vw, 34px);
	margin: 0 auto;
	max-width: var(--landing-width);
	padding: 12px calc(var(--landing-gutter) - var(--landing-header-stretch)); /* header has smaller font, stretch a bit to look visually aligned vertically */
}

.landing-nav-mark {
	align-items: center;
	display: flex;
	font-weight: 600;
	gap: 10px;
	letter-spacing: -0.012em;
	margin-right: auto;
}

/* VitePress lays its search out to fill its own nav bar; here it is one more item in the row */
.landing-nav .VPNavBarSearch {
	flex-grow: 0;
	padding-left: 0;
}

/* on a phone the links are in the menu, not in the row */
.landing-nav-links {
	align-items: center;
	display: none;
	gap: clamp(16px, 2.4vw, 28px);
}

.landing-nav-links a {
	align-items: center;
	color: var(--chalk-2);
	display: inline-flex;
	font-size: 15px;
	gap: 6px;
	padding: 4px 0;
}

.landing-nav .landing-nav-links a:hover {
	border-bottom: 2px solid var(--brand);
	color: var(--chalk);
}

/* the other language, as one more link of the row; on a phone it is in the menu (SiteMenu) */
.landing-nav .landing-nav-language {
	color: var(--chalk-2);
	font-size: 15px;
	padding: 4px 0;
	text-wrap: nowrap;
	user-select: none;
}

.landing-nav .landing-nav-language:hover {
	color: var(--chalk);
}

/* the same pill as the landing's own primary button */
.landing-nav .landing-nav-action {
	--glass-rim-base: rgb(77 255 159 / 0.6);
	background: transparent;
	border: 0;
	border-radius: 999px;
	color: var(--brand);
	corner-shape: var(--pill-shape);
	cursor: pointer;
	font-size: 15px;
	min-width: 120px;
	padding: 8px 16px;
	text-align: center;
	text-wrap: nowrap;
}

.landing-nav .landing-nav-action:hover {
	background: var(--brand-soft);
}

/* Download is the call to action; Open App sits beside it, muted; both one width (min-width above), whatever the language */
.landing-nav .landing-nav-primary {
	color: var(--brand);
	font-weight: 600;
}

.landing-nav .landing-nav-primary:hover {
	/* background: var(--brand); */
	/* box-shadow: 0 0 16px -4px var(--brand-glow); */
}

.landing-nav .landing-nav-secondary {
	--glass-rim-base: rgb(234 241 248 / 0.12);
	color: var(--chalk-2);
	font-weight: 400;
}

.landing-nav .landing-nav-secondary:hover {
	background: var(--rule-soft);
	color: var(--chalk);
}

/* the search is a pill as wide as its label and shortcut (on a phone the same, its icon in the middle) */
.landing-nav .DocSearch-Button {
	border-radius: 999px;
	corner-shape: var(--pill-shape);
	width: 140px;
}

.landing-nav .DocSearch-Button .DocSearch-Button-Container {
	margin-left: 4px;
}

/* the search's ⌘ K keys bare on its glass: VitePress draws a border round them */
.landing-nav .DocSearch-Button .DocSearch-Button-Keys .DocSearch-Button-Key {
	border: none;
}

.landing-nav-menu-button {
	align-items: center;
	background: transparent;
	border: 0;
	color: var(--chalk);
	cursor: pointer;
	display: flex;
	height: 40px;
	justify-content: center;
	padding: 0;
	width: 36px;
}

/* On a phone the row is the mark, search and the menu button; the app action is in the menu with the
   links (SiteMenu). VitePress's phone search button is 48px wide and 55px tall. */
@media (max-width: 767px) {
	.landing-nav-inner {
		column-gap: 10px;
	}

	.landing-nav .DocSearch-Button {
		height: 40px;
		justify-content: center;
		width: 140px;
	}

	.landing-nav-inner > .landing-nav-action,
	.landing-nav-inner > .landing-nav-language {
		display: none;
	}
}

/* one row, as tall as the nav VitePress offsets its sidebar and content by, less the border */
@media (min-width: 768px) {
	.landing-nav-inner {
		flex-wrap: nowrap;
		height: calc(var(--vp-nav-height) - 1px);
		padding-block: 0;
	}

	.landing-nav-links {
		display: flex;
	}

	.landing-nav-menu-button {
		display: none;
	}
}
</style>

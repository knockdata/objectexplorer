<script setup>
import YoutubePlayer from "./YoutubePlayer.vue"
import { useLanguage } from "../language/language.js"

const { translate } = useLanguage()
</script>

<template>
	<div class="hero-video-frame">
		<YoutubePlayer video="FgdjLa_Gyo0" poster="/video/song.jpg" :title="translate('ObjectExplorer, the song')" own="/video/objectexplorer.mp4" />
	</div>
</template>

<style>
.hero-video-frame {
	aspect-ratio: 16 / 9;
	border: 1px solid var(--rule);
	border-radius: 13px;
	box-shadow: 0 40px 90px -50px rgba(0, 0, 0, 0.95);
	display: block;
	overflow: hidden;
	position: relative;
}
</style>

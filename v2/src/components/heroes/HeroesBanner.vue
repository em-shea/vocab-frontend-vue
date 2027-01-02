<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppButton from '../AppButton.vue'
import HeroParade from './HeroParade.vue'
import popPrint from '../../assets/prints/heroes-board.jpg'
import bannerPrint from '../../assets/prints/hero-story.jpg'
import { bannerDone, firstPlay } from '../../lib/heroesBanner'
import { arrivals } from '../../lib/heroes'
import { useHeroesStore } from '../../stores/heroes'

// Meet the heroes (Emily, 2027-01-01). The first time on a device it pops up over
// the page while the heroes show their moves; closed, it shrinks into a small red
// banner on the profile that leads to the gallery, which explains it all. The
// banner stays until it is used or put away, or the first hero is met
// (lib/heroesBanner.js says when it shows).
const props = defineProps({
  // For previews on staging: pop up every time and remember nothing.
  preview: { type: Boolean, default: false }
})
const emit = defineEmits(['close'])
const { t } = useI18n()

// Someone who practiced before seeing this already has a hero to meet: go there.
const heroes = useHeroesStore()
const waiting = computed(() => arrivals(heroes.body).find((h) => !h.opened))

const popup = ref(props.preview || firstPlay())
const dialog = ref(null)
const card = ref(null)
const banner = ref(null)
onMounted(() => { if (popup.value) dialog.value.showModal() })

// The card shrinks to where the banner is, so it's clear where it went.
let closing = false
async function shut () {
  if (closing) return
  closing = true
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if (!calm && card.value?.animate) {
    banner.value.scrollIntoView({ block: 'nearest' })
    const from = card.value.getBoundingClientRect()
    const to = banner.value.getBoundingClientRect()
    dialog.value.classList.add('pop--leaving')
    await card.value.animate([
      { transform: 'none', opacity: 1 },
      { transform: `translate(${to.left - from.left}px, ${to.top - from.top}px) scale(${to.width / from.width}, ${to.height / from.height})`, opacity: 0 }
    ], { duration: 380, easing: 'cubic-bezier(0.5, 0, 0.2, 1)', fill: 'forwards' }).finished.catch(() => {})
  }
  dialog.value?.close()
  popup.value = false
}

function putAway () {
  if (!props.preview) bannerDone()
  emit('close')
}
</script>

<template>
  <section ref="banner" class="launch" aria-labelledby="launch-title">
    <img class="launch__print" :src="bannerPrint" alt="" aria-hidden="true">
    <h2 id="launch-title" class="launch__title">{{ t('heroesBannerTitle') }}</h2>
    <button type="button" class="launch__close" :aria-label="t('heroCardClose')" @click="putAway">
      <svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M3 3l10 10M13 3 3 13" /></svg>
    </button>
    <AppButton v-if="waiting" as="RouterLink" variant="quiet" shape="sm" class="launch__go" :to="{ name: 'new-hero', params: { n: waiting.n }, query: { turn: 1 } }">{{ t('heroCardReveal') }}</AppButton>
    <AppButton v-else as="RouterLink" variant="quiet" shape="sm" class="launch__go" :to="{ name: 'heroes' }" @click="putAway">{{ t('heroesExplainLink') }}</AppButton>

    <!-- A native modal: Escape, Close and the backdrop all leave the banner. -->
    <dialog v-if="popup" ref="dialog" class="pop" aria-labelledby="pop-title" @cancel.prevent="shut" @click="(e) => e.target === dialog && shut()">
      <div ref="card" class="pop__card" tabindex="-1" autofocus>
        <!-- One corner of a print, faint under a navy wash. -->
        <img class="pop__print" :src="popPrint" alt="" aria-hidden="true">
        <HeroParade />
        <h2 id="pop-title" class="launch__title pop__title">{{ t('heroesBannerTitle') }}</h2>
        <p class="pop__body">{{ t('heroesBannerBody') }}</p>
        <div class="pop__actions">
          <AppButton v-if="waiting" as="RouterLink" variant="quiet" shape="sm" class="launch__go" :to="{ name: 'new-hero', params: { n: waiting.n }, query: { turn: 1 } }">{{ t('heroCardReveal') }}</AppButton>
          <AppButton v-else as="RouterLink" variant="quiet" shape="sm" class="launch__go" :to="{ name: 'heroes' }" @click="putAway">{{ t('heroesExplainLink') }}</AppButton>
          <button type="button" class="pop__close" @click="shut">{{ t('heroCardClose') }}</button>
        </div>
      </div>
    </dialog>
  </section>
</template>

<style scoped>
/* Seal red with a faint print, like Getting started, in both modes. */
.launch {
  position: relative;
  isolation: isolate;
  overflow: hidden;
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: start;
  gap: var(--s-4) var(--s-2);
  padding: var(--s-6) var(--s-3) var(--s-6) var(--s-6);
  color: #FFF8EA;
  background-color: #C93F1F;
  border: var(--bw-heavy) solid var(--c-ink);
  box-shadow: var(--shadow-hard);
}
.launch__print { position: absolute; inset: 0; z-index: -1; width: 100%; height: 100%; object-fit: cover; object-position: 50% 22%; opacity: 0.16; filter: grayscale(1); mix-blend-mode: multiply; }
.launch__title { margin: 0; font-size: var(--t-lead); line-height: 1.3; color: inherit; text-wrap: balance; }
.launch__close { display: grid; place-items: center; width: 2.75rem; height: 2.75rem; margin-top: calc(-1 * var(--s-3)); padding: 0; color: inherit; background: none; border: 0; cursor: pointer; }
.launch__close svg { width: 1.125rem; height: 1.125rem; fill: none; stroke: currentColor; stroke-width: 2.2; }
.launch__close:focus-visible, .pop__close:focus-visible { outline: 2px solid currentColor; outline-offset: 2px; }
.launch__go { justify-self: start; color: #1B2140; background-color: #FAF5EA; border-color: #FAF5EA; }

.pop { width: 100%; max-width: 100%; height: 100%; max-height: 100%; margin: 0; padding: var(--s-4); overflow-y: auto; background: none; border: 0; }
.pop[open] { display: grid; place-items: center; }
.pop::backdrop { background: rgb(15 18 34 / 0.86); animation: pop-in 250ms ease-out; }
.pop--leaving::backdrop { background: transparent; transition: background-color 380ms; }
.pop__card {
  position: relative;
  isolation: isolate;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  gap: var(--s-3);
  width: 100%;
  max-width: 26rem;
  padding: var(--s-6);
  color: #F6EFDC;
  background-color: #1B2140;
  border: var(--bw-heavy) solid #F6EFDC;
  transform-origin: 0 0;
  animation: pop-in 250ms ease-out;
}
.pop__card::before { content: ''; position: absolute; inset: 0; z-index: -1; background: rgb(27 33 64 / 0.84); }
.pop__card:focus { outline: none; }
/* Enlarged, so it is a texture and not two whole prints side by side. */
.pop__print { position: absolute; inset: 0; z-index: -2; width: 100%; height: 100%; object-fit: cover; object-position: 30% 0; transform: scale(2.1); transform-origin: 62% 12%; }
.pop__title { font-size: var(--t-lg); line-height: 1.25; }
.pop__body { margin: 0; }
.pop__actions { display: flex; flex-wrap: wrap; align-items: center; gap: var(--s-3) var(--s-4); margin-top: var(--s-2); }
.pop__close { padding: var(--s-3) var(--s-2); font: inherit; font-size: var(--t-base); color: inherit; background: none; border: 0; text-decoration: underline; text-underline-offset: 0.2em; cursor: pointer; }
@keyframes pop-in { from { opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .pop__card, .pop::backdrop { animation: none; } }
/* One line on a computer. */
@media (min-width: 720px) {
  .launch { grid-template-columns: minmax(0, 1fr) auto auto; align-items: center; padding-block: var(--s-4); }
  .launch__go { grid-column: 2; grid-row: 1; }
  .launch__close { grid-column: 3; grid-row: 1; margin-top: 0; }
}
</style>

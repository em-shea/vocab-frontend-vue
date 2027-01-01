<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AppButton from '../AppButton.vue'
import HeroSprite from './HeroSprite.vue'
import wavesPrint from '../../assets/prints/patterns/waves.jpg'
import { heroById } from '../../lib/heroes'
import { bannerDone, firstPlay } from '../../lib/heroesBanner'

// Meet the heroes: a sun comes up over the marsh and five outlaws step out in
// front of it, then the words (Emily, 2027-01-01). Outlines only, so nobody is
// given away. Once per device; after that, or with reduced motion, it is a still
// picture (lib/heroesBanner.js says when it shows).
const props = defineProps({
  // For previews on staging: play every time and remember nothing.
  preview: { type: Boolean, default: false }
})
const emit = defineEmits(['close'])
const { t } = useI18n()

const play = props.preview || firstPlay()
// The tallest in the middle, weapons outward. `at` is when each steps out (ms).
const cast = computed(() => [
  ['lu-zhishen', 1100], ['hu-sanniang', 850], ['lin-chong', 600], ['wu-song', 975], ['li-kui', 1225]
].map(([id, at]) => ({ id, at, hero: heroById(id) })).filter((c) => c.hero))

function done () {
  if (!props.preview) bannerDone()
  emit('close')
}
</script>

<template>
  <section class="launch" :class="{ 'launch--play': play }" aria-labelledby="launch-title">
    <div class="launch__scene" aria-hidden="true">
      <i class="launch__sun" />
      <span v-for="c in cast" :key="c.id" class="launch__hero" :style="{ '--at': `${c.at}ms` }">
        <HeroSprite :hero="c.hero" :scale="1.5" silhouette still />
      </span>
      <i class="launch__water" :style="{ backgroundImage: `url(${wavesPrint})` }" />
    </div>
    <div class="launch__text">
      <h2 id="launch-title" class="launch__title">{{ t('heroesBannerTitle') }}</h2>
      <p>{{ t('heroesBannerBody') }}</p>
      <div class="launch__actions">
        <AppButton as="RouterLink" variant="quiet" shape="sm" class="launch__go" :to="{ name: 'quiz' }" @click="done">{{ t('heroesBannerGo') }}</AppButton>
        <button type="button" class="launch__later" @click="done">{{ t('installNotNow') }}</button>
      </div>
    </div>
  </section>
</template>

<style scoped>
/* Night navy in both modes, like the profile card. */
.launch {
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  color: #F6EFDC;
  background-color: #1B2140;
  border: var(--bw-heavy) solid var(--c-ink);
  box-shadow: var(--shadow-hard);
}
.launch__scene { position: relative; display: flex; justify-content: center; align-items: flex-end; height: 11rem; overflow: hidden; }
.launch__sun { position: absolute; left: 50%; bottom: -2.5rem; width: 12rem; height: 12rem; margin-left: -6rem; border-radius: 50%; background: #C93F1F; }
.launch__hero { position: relative; z-index: 1; flex: none; margin: 0 -1.25rem; padding-bottom: 0.9rem; }
.launch__hero:nth-child(4) { z-index: 2; }
.launch__water {
  position: absolute; z-index: 3; left: 0; right: 0; bottom: 0; height: 1.5rem;
  background-size: 9rem auto;
  border-top: 2px solid #F6EFDC;
}
.launch__text { position: relative; z-index: 4; display: flex; flex-direction: column; gap: var(--s-3); padding: var(--s-6); background-color: #1B2140; }
.launch__title { margin: 0; font-size: var(--t-xl); line-height: 1.1; color: inherit; text-wrap: balance; }
.launch__text p { margin: 0; }
.launch__actions { display: flex; flex-wrap: wrap; align-items: center; gap: var(--s-3) var(--s-4); margin-top: var(--s-2); }
.launch__go { color: #1B2140; background-color: #FAF5EA; border-color: #FAF5EA; }
.launch__later { padding: var(--s-3) var(--s-2); font: inherit; font-size: var(--t-base); color: inherit; background: none; border: 0; text-decoration: underline; text-underline-offset: 0.2em; cursor: pointer; }
.launch__later:focus-visible { outline: 2px solid currentColor; outline-offset: 2px; }

.launch--play .launch__sun { animation: sun 1.1s cubic-bezier(0.2, 0.7, 0.2, 1) both; }
.launch--play .launch__hero { animation: step-out 420ms cubic-bezier(0.2, 1.3, 0.4, 1) var(--at) both; }
.launch--play .launch__text > * { animation: words 450ms ease-out 1.75s both; }
@keyframes sun { from { transform: translateY(100%); } }
@keyframes step-out { from { transform: translateY(105%); } }
@keyframes words { from { opacity: 0; transform: translateY(0.5rem); } }
@media (prefers-reduced-motion: reduce) {
  .launch--play :is(.launch__sun, .launch__hero, .launch__text > *) { animation: none; }
}
@media (min-width: 720px) {
  .launch { flex-direction: row-reverse; align-items: stretch; }
  /* The water runs under the words too. */
  .launch__scene { flex: 1 1 50%; height: auto; min-height: 15rem; overflow: visible; }
  .launch__water { left: -100vw; }
  .launch__text { flex: 1 1 50%; justify-content: center; padding-bottom: calc(var(--s-6) + 1.5rem); background: none; }
}
</style>

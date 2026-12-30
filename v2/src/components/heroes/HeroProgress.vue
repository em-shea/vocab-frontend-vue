<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useHeroesStore } from '../../stores/heroes'
import AppButton from '../AppButton.vue'
import { arrivals, nextHero } from '../../lib/heroes'

// How many practice days until the next hero, over one solid bar that fills up
// to where you are when it comes into view (Emily, 2026-12-26). It always counts
// toward the next hero; ones not opened yet wait face down in the gallery
// (Emily, 2026-12-27). When some are waiting it says so first, or a hero arriving
// looks like the count jumping from 1 day back to 3 (Emily, 2026-12-29).
// Renders nothing while heroes are off.
defineProps({
  // The way to the collection, left out on the collection itself.
  collection: { type: Boolean, default: false },
  // 'h3' where the page puts its own heading above.
  heading: { type: String, default: 'h2' }
})
const { t } = useI18n()
const heroes = useHeroesStore()

const next = computed(() => nextHero(heroes.body))
const joined = computed(() => arrivals(heroes.body).length)
const waiting = computed(() => arrivals(heroes.body).filter((h) => !h.opened))
const title = computed(() => {
  if (next.value.done) return t('heroNextDone')
  if (next.value.today) return t('heroNextToday')
  if (next.value.first) return t('heroNextFirst', { n: next.value.left }, next.value.left)
  return t('heroNextDays', { n: next.value.left }, next.value.left)
})

const bar = ref(null)
const seen = ref(false)
let observer
const stop = () => { observer?.disconnect(); observer = null }
watch(bar, (el) => {
  stop()
  if (!el || seen.value) return
  if (!('IntersectionObserver' in window)) { seen.value = true; return }
  observer = new IntersectionObserver(([entry]) => {
    if (entry.isIntersecting) { seen.value = true; stop() }
  }, { threshold: 1 })
  observer.observe(el)
}, { flush: 'post' })
onBeforeUnmount(stop)
const width = computed(() => `${seen.value ? (100 * next.value.filled) / next.value.needed : 0}%`)
</script>

<template>
  <section v-if="heroes.enabled" class="next" aria-labelledby="next-hero-title">
    <div v-if="waiting.length" class="next__waiting">
      <p class="next__title" role="status">{{ t('heroesWaiting', { n: waiting.length }, waiting.length) }}</p>
      <!-- Not in the gallery itself, where the cards to turn over are right below. -->
      <AppButton v-if="collection" as="RouterLink" variant="primary" shape="sm" :to="{ name: 'new-hero', params: { n: waiting[0].n }, query: { turn: 1 } }">{{ t('heroCardReveal') }}</AppButton>
    </div>
    <component :is="heading" id="next-hero-title" class="next__title" :class="{ 'next__title--after': waiting.length }" aria-live="polite">{{ title }}</component>
    <div v-if="!next.done" ref="bar" class="next__bar" role="img" :aria-label="t('heroNextBar', { n: next.filled, max: next.needed })">
      <span class="next__fill" :style="{ width }" />
      <span v-for="i in next.needed - 1" :key="i" class="next__mark" :style="{ left: `${(100 * i) / next.needed}%` }" />
    </div>
    <RouterLink v-if="collection && joined" class="next__all" :to="{ name: 'heroes' }">{{ t('heroesLink') }}</RouterLink>
  </section>
</template>

<style scoped>
.next {
  display: flex;
  flex-direction: column;
  gap: var(--s-4);
  padding: var(--s-6);
  color: var(--c-ink);
  background-color: var(--c-panel);
  border: var(--bw-heavy) solid var(--c-ink);
  box-shadow: var(--shadow-hard);
}
.next__title { margin: 0; font-size: 1.25rem; line-height: 1.2; text-wrap: balance; }
/* Once heroes are waiting, they are the news and the countdown comes second. */
.next__title--after { font-size: var(--t-body-lg); }
.next__waiting { display: flex; flex-direction: column; align-items: flex-start; gap: var(--s-4); padding-bottom: var(--s-4); border-bottom: var(--bw-hair) solid var(--c-rule); }
.next__waiting .next__title { font-family: var(--f-display); font-weight: var(--w-heavy); }
.next__all { align-self: flex-start; font-size: var(--t-base); }
.next__bar { position: relative; height: 1.125rem; overflow: hidden; background-color: var(--c-sunk); border: var(--bw-rule) solid var(--c-ink); }
.next__fill { display: block; height: 100%; background-color: var(--c-red-solid); transition: width 1.2s cubic-bezier(0.3, 0.7, 0.2, 1) 0.3s; }
/* A line at each practice day. */
.next__mark { position: absolute; top: 0; bottom: 0; width: 2px; margin-left: -1px; background-color: var(--c-ink); }
@media (prefers-reduced-motion: reduce) { .next__fill { transition: none; } }
</style>

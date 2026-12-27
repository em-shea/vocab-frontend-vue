<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppButton from '../AppButton.vue'
import { useHeroesStore } from '../../stores/heroes'
import { arrivals, nextHero } from '../../lib/heroes'

// How many practice days until the next hero, over one solid bar that fills up
// to where you are when it comes into view (Emily, 2026-12-26). When the hero
// arrives the bar is full and the way to the inbox shows. Renders nothing while
// heroes are off.
const props = defineProps({
  // Only once a hero is waiting, for screens where practice was just saved.
  onlyWaiting: { type: Boolean, default: false },
  // The way to the collection, left out on the collection itself.
  collection: { type: Boolean, default: false },
  // 'h3' where the page puts its own heading above.
  heading: { type: String, default: 'h2' }
})
const { t } = useI18n()
const heroes = useHeroesStore()

const next = computed(() => nextHero(heroes.body))
const joined = computed(() => arrivals(heroes.body).filter((h) => h.opened).length)
const show = computed(() => heroes.enabled && (!props.onlyWaiting || next.value.waiting))
const title = computed(() => {
  if (next.value.waiting) return t('heroNextWaiting', { n: heroes.unopened }, heroes.unopened)
  if (next.value.done) return t('heroNextDone')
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
  <section v-if="show" class="next" aria-labelledby="next-hero-title">
    <component :is="heading" id="next-hero-title" class="next__title" aria-live="polite">{{ title }}</component>
    <div v-if="!next.done || next.waiting" ref="bar" class="next__bar" role="img" :aria-label="t('heroNextBar', { n: next.filled, max: next.needed })">
      <span class="next__fill" :style="{ width }" />
      <span v-for="i in next.needed - 1" :key="i" class="next__mark" :style="{ left: `${(100 * i) / next.needed}%` }" />
    </div>
    <AppButton v-if="next.waiting" as="RouterLink" variant="solid" shape="sm" class="next__open" :to="{ name: 'inbox' }">{{ t('heroOpenInbox') }}</AppButton>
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
.next__all { align-self: flex-start; font-size: var(--t-base); }
.next__bar { position: relative; height: 1.125rem; overflow: hidden; background-color: var(--c-sunk); border: var(--bw-rule) solid var(--c-ink); }
.next__fill { display: block; height: 100%; background-color: var(--c-red-solid); transition: width 1.2s cubic-bezier(0.3, 0.7, 0.2, 1) 0.3s; }
/* A line at each practice day. */
.next__mark { position: absolute; top: 0; bottom: 0; width: 2px; margin-left: -1px; background-color: var(--c-ink); }
@media (prefers-reduced-motion: reduce) { .next__fill { transition: none; } }
.next__open { align-self: flex-start; }
@media (max-width: 719px) { .next__open { align-self: stretch; } }
</style>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AppButton from '../AppButton.vue'
import { useHeroesStore } from '../../stores/heroes'
import { arrivals, nextHero } from '../../lib/heroes'

// "Your next hero": one box for each practice day it takes, filled as they are
// done (Emily, 2026-12-26). When the hero arrives the bar is full and the way
// to the inbox shows. Renders nothing while heroes are off.
const props = defineProps({
  // Only once a hero is waiting, for screens where practice was just saved.
  onlyWaiting: { type: Boolean, default: false },
  // The way to the collection, left out on the collection itself.
  collection: { type: Boolean, default: false }
})
const { t } = useI18n()
const heroes = useHeroesStore()

const next = computed(() => nextHero(heroes.body))
const joined = computed(() => arrivals(heroes.body).filter((h) => h.opened).length)
const show = computed(() => heroes.enabled && (!props.onlyWaiting || next.value.waiting))
const note = computed(() => {
  if (next.value.waiting) return t('heroNextWaiting', { n: heroes.unopened }, heroes.unopened)
  if (next.value.done) return t('heroNextDone')
  if (next.value.first) return t('heroNextFirst', { n: next.value.left }, next.value.left)
  return t('heroNextDays', { n: next.value.left }, next.value.left)
})
</script>

<template>
  <section v-if="show" class="next" aria-labelledby="next-hero-title">
    <div class="next__top">
      <h2 id="next-hero-title" class="next__title">{{ t('heroNextTitle') }}</h2>
      <RouterLink v-if="collection && joined" class="next__all" :to="{ name: 'heroes' }">{{ t('heroesLink', { n: joined }) }}</RouterLink>
    </div>
    <div v-if="!next.done || next.waiting" class="next__bar" role="img" :aria-label="t('heroNextBar', { n: next.filled, max: next.needed })">
      <span v-for="i in next.needed" :key="i" class="next__day" :class="{ 'next__day--done': i <= next.filled }" />
    </div>
    <p class="next__note" role="status">{{ note }}</p>
    <AppButton v-if="next.waiting" as="RouterLink" variant="solid" shape="sm" class="next__open" :to="{ name: 'inbox' }">{{ t('heroOpenInbox') }}</AppButton>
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
.next__top { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: var(--s-1) var(--s-4); }
.next__title { margin: 0; font-size: var(--t-md); }
.next__all { font-size: var(--t-base); }
.next__bar { display: flex; gap: var(--s-2); }
.next__day { flex: 1; height: 1rem; border: var(--bw-rule) solid var(--c-ink); background-color: transparent; }
.next__day--done { background-color: var(--c-red-solid); }
.next__note { margin: 0; font-size: var(--t-body); color: var(--c-body); }
.next__open { align-self: flex-start; }
@media (max-width: 719px) { .next__open { align-self: stretch; } }
</style>

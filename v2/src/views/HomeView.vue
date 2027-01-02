<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

import SiteNav from '../components/SiteNav.vue'
import HomeHero from '../components/home/HomeHero.vue'
import HomeLeaderboard from '../components/home/HomeLeaderboard.vue'
import ChooseStudy from '../components/home/ChooseStudy.vue'
import DailyEmail from '../components/home/DailyEmail.vue'
import ReadYourWay from '../components/home/ReadYourWay.vue'
import StudyWays from '../components/home/StudyWays.vue'
import CollectHeroes from '../components/home/CollectHeroes.vue'
import SiteFooter from '../components/SiteFooter.vue'
import ClosingBand from '../components/home/ClosingBand.vue'

import { HEROES_INVITE, HEROES_LAUNCHED } from '../featureFlags'

// Placeholder artwork throughout: Kuniyoshi's One Hundred and Eight Heroes of
// the Popular Water Margin, public domain. See src/assets/prints/README.md.
//
// Two versions of the page come from the same sections. The flag picks one;
// ?home=heroes or ?home=launch overrides it for preview and tests. Sections
// that differ only a little take a `heroes` prop, so a copy fix lands in both.

const route = useRoute()
const heroes = computed(() => {
  const override = route.query.home
  if (override === 'heroes') return true
  if (override === 'launch') return false
  return HEROES_LAUNCHED
})
</script>

<template>
  <div class="page">

    <div class="page__inner">
      <SiteNav />

      <HomeHero :heroes="heroes" />
      <ChooseStudy :heroes="heroes" />
      <!-- The daily word and simplified/traditional on a band of darker paper
           (Emily, 2026-11-30). Pick your level stays on the page's paper so the
           band doesn't cut through the top of the page (2026-12-13). -->
      <div class="band">
        <DailyEmail />
        <ReadYourWay />
      </div>
      <StudyWays :heroes="heroes" />
      <!-- After the practice sections, as what practice earns you (Emily,
           2026-12-14; it was right under the hero). -->
      <HomeLeaderboard />
      <CollectHeroes v-if="heroes || HEROES_INVITE" />
      <ClosingBand :heroes="heroes" />
      <SiteFooter />
    </div>

  </div>
</template>

<style scoped>
.page { display: flex; flex-direction: column; gap: var(--s-6); min-height: 100vh; padding: 0 0 var(--s-6); }

.page__inner {
  display: flex;
  flex-direction: column;
  /* Space above each section heading: 48px on a phone, 64px wider (was 96px;
     Emily, 2026-11-24). The first section sits 48px under the nav either way. */
  gap: var(--s-12);
  width: 100%;
  max-width: var(--page-max);
  margin: 0 auto;
  padding: 0 var(--s-4);
}

/* Full-width background without leaving the page column; sections inside are
   spaced further apart so each reads as its own (Emily, 2026-11-30). */
.band {
  display: flex;
  flex-direction: column;
  gap: var(--s-16);
  padding-block: var(--s-12);
  background-color: var(--c-sunk);
  box-shadow: 0 0 0 100vmax var(--c-sunk);
  clip-path: inset(0 -100vmax);
}

@media (min-width: 720px) {
  .band { gap: var(--s-24); padding-block: var(--s-16); }
  .page__inner { padding: 0 var(--s-14); gap: var(--s-16); }
  .page__inner > :deep(.quest) { margin-top: calc(var(--s-12) - var(--s-16)); }
}
</style>

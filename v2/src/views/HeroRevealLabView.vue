<script setup>
import { computed, ref } from 'vue'
import HeroCard from '../components/HeroCard.vue'
import { heroIds, heroById } from '../lib/heroes'

// Internal preview: the "new hero revealed" moment for every hero in the app,
// without having to earn them. Headings here are hard-coded English.
const heroes = heroIds.map(heroById)

const current = ref(0)
// Bumped on every replay so the card remounts and the reveal runs again.
const run = ref(0)
const hero = computed(() => heroes[current.value])
const show = (i) => { current.value = i; run.value++ }
</script>

<template>
  <main class="lab">
    <h1>New hero reveal</h1>
    <p class="lab__note">
      Tap the lattice doors of the Hall of Subduing Demons: they burst open, the hero shimmers into view and plays their battle move, then the card's details fade in one by one. Tap the hero to see the move again, or tap the turn icon in the corner for the full print and their story.
    </p>

    <div class="pick" role="group" aria-label="Hero">
      <button
        v-for="(h, i) in heroes"
        :key="h.nameEn"
        type="button"
        class="pick__btn"
        :aria-pressed="String(i === current)"
        @click="show(i)"
      >{{ h.nameEn }}</button>
    </div>

    <div class="slot">
      <HeroCard :key="`${current}-${run}`" :hero="hero" variant="full-art" reveal flippable />
    </div>

    <button type="button" class="replay" @click="run++">Replay the reveal</button>
  </main>
</template>

<style scoped>
.lab {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--s-4);
  max-width: var(--page-max);
  margin: 0 auto;
  padding: var(--s-8) var(--s-4) var(--s-16);
}
.lab h1 { margin: 0; }
.lab__note { margin: 0; max-width: 34rem; color: var(--c-muted); text-align: center; }
.pick { display: flex; flex-wrap: wrap; justify-content: center; gap: var(--s-2); }
.pick__btn,
.replay {
  font: inherit;
  font-weight: 600;
  padding: var(--s-2) var(--s-3);
  color: var(--c-ink);
  background: var(--c-panel);
  border: var(--bw-rule) solid var(--c-ink);
  cursor: pointer;
}
.pick__btn[aria-pressed='true'] { color: var(--c-on-button); background: var(--c-button); }
.pick__btn:focus-visible,
.replay:focus-visible { outline: 2px solid var(--c-red); outline-offset: 2px; }
.slot { width: 100%; max-width: 320px; }
</style>

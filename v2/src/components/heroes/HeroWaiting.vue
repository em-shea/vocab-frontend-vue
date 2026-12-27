<script setup>
import { useI18n } from 'vue-i18n'

// A hero who has joined but hasn't been met: the back of the card, face down in
// the gallery, the same size as the cards around it. Opening it starts the
// reveal. The same for every hero, so it gives nothing away. The full-size back
// is in HeroCard.vue (.cardback).
defineProps({ n: { type: Number, required: true } })
const { t } = useI18n()
</script>

<template>
  <RouterLink class="waiting" :to="{ name: 'new-hero', params: { n } }" :aria-label="t('heroCardReveal')">
    <span class="waiting__field"><i class="waiting__seal" /></span>
  </RouterLink>
</template>

<style scoped>
.waiting {
  --paper: var(--c-ground);
  --stamp: var(--paper);
  display: block;
  box-sizing: border-box;
  aspect-ratio: 63 / 88;
  padding: 6px;
  background: var(--paper);
  border: 3px solid var(--c-ink);
  box-shadow: var(--shadow-hard);
}
[data-theme='dark'] .waiting { --paper: var(--c-panel); --stamp: var(--c-ink); }
.waiting:focus-visible { outline: 3px solid var(--c-red); outline-offset: 3px; }
.waiting__field { display: grid; place-items: center; box-sizing: border-box; height: 100%; border: 3px solid var(--c-ink); }
.waiting__seal {
  width: 58%;
  aspect-ratio: 1;
  background:
    url('../../assets/sprites/card-back-seal.png') center / 100% 100% no-repeat,
    linear-gradient(var(--stamp), var(--stamp)) center / 77% 77% no-repeat;
}
@media (min-width: 720px) { .waiting { aspect-ratio: 63 / 75; } }
</style>

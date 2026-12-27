<script setup>
import { useI18n } from 'vue-i18n'

// A hero who has joined but hasn't been met: the back of the card, face down in
// the gallery, the same size as the cards around it. Opening it starts the
// reveal, and the card turns over without a second tap (?turn=1). The same for every hero, so it gives nothing away. The full-size back
// is in HeroCard.vue (.cardback).
defineProps({ n: { type: Number, required: true } })
const { t } = useI18n()
</script>

<template>
  <RouterLink class="waiting" :to="{ name: 'new-hero', params: { n }, query: { turn: 1 } }" :aria-label="t('heroCardReveal')">
    <span class="waiting__field"><i class="waiting__seal" /></span>
    <span class="waiting__hint" aria-hidden="true">{{ t('heroCardRevealLabel') }}</span>
  </RouterLink>
</template>

<style scoped>
.waiting {
  --paper: var(--c-ground);
  --stamp: var(--paper);
  position: relative;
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
/* The same button as on the full-size back; the whole card is the link. */
.waiting__hint {
  position: absolute;
  left: 50%;
  top: 83%;
  translate: -50% -50%;
  padding: 0.3rem var(--s-3);
  font-family: var(--f-label);
  font-size: var(--t-sm);
  font-weight: var(--w-black);
  line-height: 1.2;
  white-space: nowrap;
  color: var(--c-ink);
  background: var(--paper);
  border: 3px solid var(--c-ink);
}
@media (hover: hover) { .waiting:hover .waiting__hint { color: var(--paper); background: var(--c-ink); } }
@media (min-width: 720px) { .waiting { aspect-ratio: 63 / 75; } }
</style>

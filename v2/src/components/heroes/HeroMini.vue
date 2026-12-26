<script setup>
import { useI18n } from 'vue-i18n'
import HeroSprite from './HeroSprite.vue'

// A small card in the collection. The banners' wave pattern behind the hero, no print; the
// print shows when the card is opened. Name only: a nickname here had no
// translation beside it, so it waits for the full card. The hero stands still:
// a whole page of idle loops is too much (Emily, 2026-12-26).
defineProps({ hero: { type: Object, required: true } })
defineEmits(['open'])
const { t, locale } = useI18n()
const scale = window.matchMedia?.('(min-width: 720px)').matches ? 4 : 3
</script>

<template>
  <button type="button" class="mini" :class="hero.tier === '天罡' ? 'mini--heavenly' : 'mini--earthly'"
    :aria-label="t('heroesOpenCard', { name: locale === 'cn' ? hero.name : hero.nameEn })" @click="$emit('open')">
    <span class="mini__plate">
      <span class="mini__name brush" lang="zh-Hans">{{ hero.name }}</span>
      <span v-if="locale !== 'cn'" class="mini__pinyin">{{ hero.pinyin }}</span>
      <span class="mini__rank">{{ hero.rank }}</span>
    </span>
    <span class="mini__figure"><i class="mini__shade" /><HeroSprite :hero="hero" :scale="scale" still /></span>
  </button>
</template>

<style scoped>
.mini {
  --tier: var(--c-red-solid);
  position: relative;
  display: flex;
  flex-direction: column;
  width: 100%;
  aspect-ratio: 63 / 88;
  padding: var(--s-2);
  overflow: hidden;
  font: inherit;
  text-align: left;
  color: var(--c-ink);
  /* Paper in dark mode too: the sprites are drawn for it, and navy ones vanish on navy. */
  background-color: #F6EEDC;
  border: 3px solid var(--tier);
  box-shadow: var(--shadow-hard);
  cursor: pointer;
}
/* The red banners' wave pattern, in cream (Emily, 2026-12-26). */
.mini::before {
  content: '';
  position: absolute;
  inset: 0;
  background: url('../../assets/prints/patterns/waves.jpg') 0 0 / 9rem auto;
  filter: grayscale(1) contrast(1.2) sepia(1) saturate(1.3);
  mix-blend-mode: multiply;
  opacity: 0.2;
}
.mini--earthly { --tier: #1B2140; }
/* The plate goes dark in dark mode, so its number can't stay navy. */
.mini--earthly .mini__rank { color: var(--c-ink); }
.mini:focus-visible { outline: 3px solid var(--c-red); outline-offset: 3px; }
.mini__plate { position: relative; z-index: 1; display: flex; flex-direction: column; gap: 2px; padding: 5px 8px 6px; background-color: var(--c-panel); border: var(--bw-rule) solid var(--c-ink); }
.mini__name { font-size: 1.5rem; line-height: 1.1; white-space: nowrap; }
.mini__pinyin { font-size: 0.8125rem; line-height: 1.25; color: var(--c-pinyin); }
.mini__rank { position: absolute; top: 4px; right: 5px; font-family: var(--f-display); font-size: 0.6875rem; font-weight: var(--w-black); line-height: 1; color: var(--tier); }
.mini__figure { position: relative; flex: 1; display: flex; align-items: flex-end; justify-content: center; min-height: 0; }
.mini__shade { position: absolute; left: 50%; bottom: 0; width: 4.5rem; height: 0.75rem; transform: translateX(-50%); border-radius: 50%; background: rgb(27 33 64 / 0.35); }
@media (min-width: 720px) {
  .mini { padding: var(--s-3); }
  .mini__name { font-size: 1.875rem; }
  .mini__shade { width: 6rem; height: 1rem; }
}
</style>

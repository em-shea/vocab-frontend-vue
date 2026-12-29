<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { fitScale } from '../../lib/heroes'
import HeroSprite from './HeroSprite.vue'

// A small card in the collection. Textured paper behind the hero, no print; the print
// shows when the card is opened. Name only: a nickname here had no
// translation beside it, so it waits for the full card. The hero stands still:
// a whole page of idle loops is too much (Emily, 2026-12-26).
const props = defineProps({ hero: { type: Object, required: true } })
defineEmits(['open'])
const { t, locale } = useI18n()
// As large as the card has room for, whatever its width (Emily, 2026-12-27: too
// much empty paper over their heads). The same for every hero, so nobody looks
// bigger than they are.
const figure = ref(null)
const scale = ref(3)
const measure = () => { if (figure.value) scale.value = fitScale(figure.value.clientWidth, figure.value.clientHeight) }
let observer
onMounted(() => {
  measure()
  if ('ResizeObserver' in window) { observer = new ResizeObserver(measure); observer.observe(figure.value) }
})
onBeforeUnmount(() => observer?.disconnect())
// The paper starts at a different place on each card, so no two look the same.
const paperAt = `-${(props.hero.rank * 73) % 320}px -${(props.hero.rank * 131) % 320}px`
</script>

<template>
  <button type="button" class="mini" :class="hero.tier === '天罡' ? 'mini--heavenly' : 'mini--earthly'" :style="{ backgroundPosition: paperAt }"
    :aria-label="t('heroesOpenCard', { name: locale === 'cn' ? hero.name : hero.nameEn })" @click="$emit('open')">
    <span class="mini__plate">
      <span class="mini__name brush" lang="zh-Hans">{{ hero.name }}</span>
      <span v-if="locale !== 'cn'" class="mini__pinyin">{{ hero.pinyin }}</span>
      <span class="mini__rank">{{ hero.rank }}</span>
    </span>
    <span ref="figure" class="mini__figure" :style="{ '--k': scale }"><i class="mini__shade" /><HeroSprite :hero="hero" :scale="scale" still /></span>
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
  background: #EFE8D8 url('../../assets/prints/patterns/paper.jpg') 0 0 / 320px 320px;
  border: 3px solid var(--tier);
  box-shadow: var(--shadow-hard);
  cursor: pointer;
}
.mini--earthly { --tier: #1B2140; }
/* The plate goes dark in dark mode, so its number takes the text colors, which
   lighten there: the frame's red and navy are too dark on it. */
.mini--heavenly .mini__rank { color: var(--c-red); }
.mini--earthly .mini__rank { color: var(--c-ink); }
.mini:focus-visible { outline: 3px solid var(--c-red); outline-offset: 3px; }
.mini__plate { position: relative; z-index: 1; display: flex; flex-direction: column; gap: 2px; padding: 5px 8px 6px; background-color: var(--c-panel); border: var(--bw-rule) solid var(--c-ink); }
.mini__name { font-size: 1.5rem; line-height: 1.1; white-space: nowrap; }
.mini__pinyin { font-size: 0.8125rem; line-height: 1.25; color: var(--c-pinyin); }
.mini__rank { position: absolute; top: 4px; right: 5px; font-family: var(--f-display); font-size: 0.6875rem; font-weight: var(--w-black); line-height: 1; }
.mini__figure { position: relative; flex: 1; display: flex; align-items: flex-end; justify-content: center; min-height: 0; }
.mini__shade { position: absolute; left: 50%; bottom: 0; width: calc(24px * var(--k)); height: calc(4px * var(--k)); transform: translateX(-50%); border-radius: 50%; background: rgb(27 33 64 / 0.35); }
@media (min-width: 720px) {
  /* Shorter than a real card, which keeps the hero (sized to fit) from looming. */
  .mini { padding: var(--s-3); aspect-ratio: 63 / 75; }
  .mini__name { font-size: 1.875rem; }
}
</style>

<script setup>
import { computed, inject, nextTick, ref, useId, watch } from 'vue'
import { useI18n } from 'vue-i18n'

// A hero's story on the back of the card. The first "Liangshan" (梁山) is a
// button that says what it is, since nearly every story mentions it and most
// readers don't know the novel. It looks and works like the pinyin words
// (HeroLine): hover shows the bubble, a tap pins it, and one is open per card.
const props = defineProps({ text: { type: String, required: true }, zh: { type: Boolean, default: false } })
const { t } = useI18n()
const id = `hs-${useId()}`
const ctx = inject('heroPinyin', null)
const local = ref(null)
const openId = computed({
  get: () => (ctx ? ctx.openId.value : local.value),
  set: (v) => { if (ctx) ctx.openId.value = v; else local.value = v }
})
const term = computed(() => (props.zh ? '梁山' : 'Liangshan'))
const parts = computed(() => {
  const i = props.text.indexOf(term.value)
  return i < 0 ? null : [props.text.slice(0, i), props.text.slice(i + term.value.length)]
})
const gloss = computed(() => t('heroCardLiangshan', {}, { locale: props.zh ? 'cn' : 'en' }))

// Keep the bubble inside the card face.
const word = ref(null)
const tip = ref(null)
const place = () => {
  const face = word.value?.closest('.face')
  if (!face || !tip.value) return
  tip.value.style.setProperty('--tip-x', '0px')
  const f = face.getBoundingClientRect()
  const r = tip.value.getBoundingClientRect()
  const over = r.right - (f.right - 12)
  if (over > 0) tip.value.style.setProperty('--tip-x', `${-over}px`)
}
const hover = ref(false)
const shown = computed(() => openId.value === id || hover.value)
// In the page only while shown, so the story itself reads and copies cleanly.
watch(shown, (on) => { if (on) nextTick(place) })
const toggle = () => {
  openId.value = openId.value === id ? null : id
}
</script>

<template>
  <span v-if="parts">{{ parts[0] }}<span ref="word" class="gl" :class="{ 'gl--open': shown }" @pointerenter="(e) => { hover = e.pointerType === 'mouse' }" @pointerleave="hover = false"><button type="button" class="gl__btn" :aria-expanded="openId === id" :aria-describedby="shown ? id : null" @click="toggle">{{ term }}</button><span v-if="shown" :id="id" ref="tip" class="gl__tip">{{ gloss }}</span></span>{{ parts[1] }}</span>
  <span v-else>{{ text }}</span>
</template>

<style scoped>
.gl { position: relative; }
.gl__btn {
  display: inline; appearance: none; margin: 0; padding: 0; border: 0; background: none; font: inherit; color: inherit; cursor: pointer;
  text-decoration: underline dotted 1px var(--c-muted); text-underline-offset: 0.22em; -webkit-tap-highlight-color: transparent;
}
.gl--open .gl__btn { text-decoration: underline solid 1px var(--c-seal); }
.gl__tip {
  position: absolute; left: var(--tip-x, 0); bottom: 100%; z-index: 20; margin-bottom: 4px; width: max-content; max-width: 13rem; padding: 6px 8px;
  font-family: var(--f-ui); font-size: var(--t-sm); line-height: 1.35; text-align: start; white-space: normal;
  color: var(--c-on-button); background-color: var(--c-fill); box-shadow: 2px 2px 0 rgb(var(--c-shadow-rgb) / 0.3); pointer-events: none;
}
</style>

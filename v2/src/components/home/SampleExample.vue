<script setup>
// The word's first example sentence, under a sample card on the home page
// (Emily, 2026-12-14: taller cards with an example to fill the space beside
// the level list).
import { ref, watch } from 'vue'
import { examplesFor } from '../../lib/examples'
import { usePreferencesStore } from '../../stores/preferences'

const props = defineProps({ word: { type: Object, required: true } })
const prefs = usePreferencesStore()
const example = ref(null)

watch(
  () => [props.word, prefs.isTraditional],
  async ([word, traditional]) => {
    example.value = (await examplesFor(word, traditional))[0] ?? null
  },
  { immediate: true }
)
</script>

<template>
  <div v-if="example" class="example">
    <p class="hanzi example__zh">{{ example.zh }}</p>
    <p class="pinyin example__pinyin">{{ example.pinyin }}</p>
    <p class="example__en">{{ example.en }}</p>
  </div>
</template>

<style scoped>
.example {
  display: flex;
  flex-direction: column;
  gap: var(--s-1);
  margin-top: auto;
  padding-top: var(--s-3);
  border-top: var(--bw-hair) solid var(--c-rule);
}
.example p { margin: 0; }
.example__zh { font-size: var(--t-lead); color: var(--c-ink); }
.example__pinyin { font-size: var(--t-sm); color: var(--c-muted); }
.example__en { font-size: var(--t-sm); color: var(--c-body); }
</style>

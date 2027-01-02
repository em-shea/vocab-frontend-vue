<script setup>
// A heading that opens and closes what is under it: More lists in Settings, Badges
// on the heroes page. The page hides the content itself (v-if on the same model).
defineProps({
  // Heading level.
  as: { type: String, default: 'h2' }
})
const open = defineModel({ type: Boolean, default: false })
</script>

<template>
  <component :is="as" class="toggle">
    <button type="button" class="toggle__button" :aria-expanded="open" @click="open = !open">
      <slot />
      <svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M3 5.5 8 10.5l5-5" /></svg>
    </button>
  </component>
</template>

<style scoped>
.toggle { font-size: var(--t-lead); }
.toggle__button { display: inline-flex; align-items: center; gap: var(--s-2); min-height: 2.75rem; padding: 0; font: inherit; color: inherit; background: none; border: 0; cursor: pointer; }
.toggle__button svg { width: 1rem; height: 1rem; fill: none; stroke: var(--c-red); stroke-width: 2.2; transition: transform 150ms; }
.toggle__button[aria-expanded='true'] svg { transform: rotate(180deg); }
@media (prefers-reduced-motion: reduce) { .toggle__button svg { transition: none; } }
</style>

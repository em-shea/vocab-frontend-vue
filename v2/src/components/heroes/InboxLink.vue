<script setup>
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useAuthStore } from '../../stores/auth'
import { useHeroesStore } from '../../stores/heroes'

// The scroll in the header, with a red dot while a hero waits to be opened
// (Emily, 2026-12-27). Screen readers hear how many. Only for people heroes are
// on for. It is on every screen, so it loads the heroes.
const { t } = useI18n()
const auth = useAuthStore()
const heroes = useHeroesStore()

watch(() => auth.signedIn, (signedIn) => {
  if (!signedIn) heroes.clear()
  else if (heroes.status === 'idle') heroes.load()
}, { immediate: true })

const label = computed(() => (heroes.unopened ? t('inboxLinkNew', { n: heroes.unopened }) : t('inboxTitle')))
</script>

<template>
  <RouterLink v-if="auth.signedIn && heroes.enabled" class="inbox" :to="{ name: 'inbox' }" :aria-label="label">
    <svg viewBox="0 0 24 24" width="28" height="28" aria-hidden="true" focusable="false">
      <g class="inbox__scroll" transform="translate(-.8 1.2)">
        <path d="M6.6 5.4h10.8v11.8c0 2 1 3.4 2 3.4H4.6c1.2 0 2-1.4 2-3.4z" />
        <g v-for="side in ['', 'translate(24 0) scale(-1 1)']" :key="side" :transform="side || undefined">
          <path d="M1.6 17.2V5.6a2.5 2.5 0 0 1 5 0v11.6" />
          <path d="M4.6 20.6a3 3 0 0 1-3-3.2c0-1.4 1.1-2.4 2.5-2.4s2.5 1 2.5 2.2-.8 1.7-1.6 1.7-1.2-.6-1.1-1.3" />
        </g>
      </g>
      <circle v-if="heroes.unopened" class="inbox__dot" cx="22.6" cy="3" r="3.6" />
    </svg>
  </RouterLink>
</template>

<style scoped>
.inbox { position: relative; display: grid; place-items: center; width: 2.75rem; height: 2.75rem; margin-block: calc(-1 * var(--s-2)); color: var(--c-ink); }
.inbox svg { display: block; overflow: visible; }
.inbox__scroll { fill: var(--c-sunk); stroke: currentColor; stroke-width: 1.6; stroke-linecap: round; stroke-linejoin: round; }
[data-theme='dark'] .inbox__scroll { fill: var(--c-raised); }
.inbox__dot { fill: var(--c-red-solid); stroke: var(--c-ground); stroke-width: 1.4; }
</style>

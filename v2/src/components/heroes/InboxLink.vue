<script setup>
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useAuthStore } from '../../stores/auth'
import { useHeroesStore } from '../../stores/heroes'

// The envelope in the header, with how many heroes wait to be opened. Only for
// people heroes are on for. It is on every screen, so it loads the heroes.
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
  <RouterLink v-if="auth.signedIn && heroes.enabled" class="inbox" active-class="inbox--current" :to="{ name: 'inbox' }" :aria-label="label">
    <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true" focusable="false"><rect x="3" y="5" width="18" height="14" /><path d="m3.5 6 8.5 7 8.5-7" /></svg>
    <span v-if="heroes.unopened" class="inbox__count" aria-hidden="true">{{ heroes.unopened }}</span>
  </RouterLink>
</template>

<style scoped>
.inbox { position: relative; display: grid; place-items: center; width: 2.75rem; height: 2.75rem; margin-block: calc(-1 * var(--s-2)); color: var(--c-ink); }
.inbox--current { color: var(--c-seal); }
.inbox__count {
  position: absolute;
  top: 0;
  right: 0;
  min-width: 1.25rem;
  height: 1.25rem;
  padding: 0 0.25rem;
  display: grid;
  place-items: center;
  font-size: 0.75rem;
  font-weight: 700;
  line-height: 1;
  color: var(--c-on-red);
  background-color: var(--c-red-solid);
}
</style>

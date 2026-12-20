<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

// "‹ Back" at the top of screens that aren't tabs (Emily, 2026-12-20). The
// installed app has no browser back button, so these screens need their own
// way out. Goes to the previous screen in the app when there is one, so the
// place you came from (and its scroll) is kept; otherwise, opened straight from
// a link, to Profile when signed in and home when not.
const { t } = useI18n()
const router = useRouter()
const auth = useAuthStore()

const fallback = computed(() => (auth.signedIn ? { name: 'profile' } : { path: '/' }))

function go (event) {
  if (typeof window !== 'undefined' && window.history.state?.back) {
    event.preventDefault()
    router.back()
  }
}
</script>

<template>
  <RouterLink class="back" :to="fallback" @click="go">
    <svg class="back__chev" viewBox="0 0 12 12" aria-hidden="true"><path d="M7.5 2.5 4 6l3.5 3.5" /></svg>
    {{ t('back') }}
  </RouterLink>
</template>

<style scoped>
.back {
  display: inline-flex;
  align-items: center;
  gap: var(--s-1);
  align-self: flex-start;
  /* A thumb-sized target without looking like a button. */
  min-height: 44px;
  margin: calc(-1 * var(--s-6)) 0 calc(-1 * var(--s-3));
  color: var(--c-ink);
  font-size: var(--t-base);
  text-decoration: none;
}
.back:hover { text-decoration: underline; text-underline-offset: 3px; }
.back__chev { width: 14px; height: 14px; fill: none; stroke: currentColor; stroke-width: 1.8; }
</style>

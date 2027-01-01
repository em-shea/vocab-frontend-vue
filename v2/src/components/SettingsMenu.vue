<script setup>
import { ref, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import { useAuthStore } from '../stores/auth'
import CogIcon from './CogIcon.vue'
import ReadingSettings from './settings/ReadingSettings.vue'

// The cog in the header. Signed in, it leads to the Settings page, which holds
// everything about the account (2027-01-01; it was a globe menu, and a separate
// Profile settings page). Signed out there are only the reading settings, so they
// open in a small menu under it.

const { t } = useI18n()
const auth = useAuthStore()

const open = ref(false)
const root = ref(null)
const panel = ref(null)

async function toggle () {
  open.value = !open.value
  if (open.value) {
    await nextTick()
    panel.value?.querySelector('button')?.focus()
  }
}

function close ({ refocus = false } = {}) {
  if (!open.value) return
  open.value = false
  if (refocus) root.value?.querySelector('.cog')?.focus()
}

function onPointerDown (event) {
  if (root.value && !root.value.contains(event.target)) close()
}

function onKeydown (event) {
  if (event.key === 'Escape') close({ refocus: true })
}

onMounted(() => {
  document.addEventListener('pointerdown', onPointerDown)
  document.addEventListener('keydown', onKeydown)
})
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', onPointerDown)
  document.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <RouterLink v-if="auth.signedIn" class="cog" active-class="cog--current" :to="{ name: 'settings' }" :aria-label="t('settingsTitle')"><CogIcon /></RouterLink>
  <div v-else ref="root" class="lang">
    <button
      type="button"
      class="cog"
      :aria-expanded="open"
      aria-haspopup="true"
      :aria-label="t('settingsTitle')"
      @click="toggle"
    >
      <CogIcon />
    </button>

    <div v-if="open" ref="panel" class="menu" role="dialog" :aria-label="t('settingsTitle')">
      <ReadingSettings />
    </div>
  </div>
</template>

<style scoped>
.lang { position: relative; }

.cog {
  display: grid;
  place-items: center;
  width: 2.5rem;
  height: 2.5rem;
  padding: 0;
  background-color: transparent;
  border: var(--bw-hair) solid var(--c-rule);
  color: var(--c-ink);
  cursor: pointer;
}
.cog svg { width: 1.375rem; height: 1.375rem; }

.cog:hover { border-color: var(--c-ink); }
.cog[aria-expanded='true'], .cog--current { background-color: var(--c-panel); border-color: var(--c-ink); }

.menu {
  position: absolute;
  top: calc(100% + var(--s-2));
  right: 0;
  z-index: 20;
  width: max-content;
  min-width: 15rem;
  display: flex;
  flex-direction: column;
  gap: var(--s-4);
  padding: var(--s-4);
  background-color: var(--c-raised);
  border: var(--bw-rule) solid var(--c-ink);
  border-radius: var(--r-lg);
  box-shadow: var(--shadow-lift);
}

/* The cog sits at the right of the bar, so the menu opens leftward from it,
   and on a phone it never grows wider than the screen. */
@media (max-width: 480px) {
  .menu { min-width: 0; width: min(20rem, calc(100vw - 2 * var(--s-4))); }
}
</style>

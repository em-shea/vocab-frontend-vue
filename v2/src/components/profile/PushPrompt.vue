<script setup>
// In the installed app, after the first practice saved there, in the spot the
// install banner held and red like it (Emily, 2026-12-11), so the two never
// come back to back. Shown only where push can work and the browser hasn't
// asked yet: the app opened from the home screen, push supported, the browser's
// permission still unasked. "Not now" hides it on this device for 30 days.
// Same switch as on Profile settings (lib/push).
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '../AppButton.vue'
import wavesPrint from '../../assets/prints/patterns/waves.jpg'
import { pushState, isSubscribed, subscribe } from '../../lib/push'
import { api, APP_ACTIVITY_KEY } from '../../api/client'

const { t } = useI18n()
const KEY = 'hhtt.pushPromptDismissed'
const DAYS = 30

const shown = ref(false)
const busy = ref(false)
const failed = ref(false)

function standalone () {
  return window.matchMedia?.('(display-mode: standalone)').matches || navigator.standalone === true
}

function dismissedRecently () {
  try {
    const at = Number(localStorage.getItem(KEY))
    return Boolean(at) && Date.now() - at < DAYS * 86400000
  } catch {
    return false
  }
}

function practicedInApp () {
  try { return localStorage.getItem(APP_ACTIVITY_KEY) === '1' } catch { return false }
}

onMounted(async () => {
  if (!standalone() || !practicedInApp() || pushState() !== 'ok' || dismissedRecently()) return
  if (Notification.permission !== 'default') return
  shown.value = !(await isSubscribed().catch(() => true))
})

function notNow () {
  try { localStorage.setItem(KEY, String(Date.now())) } catch {}
  shown.value = false
}

async function turnOn () {
  busy.value = true
  failed.value = false
  try {
    // Push replaces the daily email, so they aren't sent the words twice;
    // product announcements carry on. Back on from Profile settings.
    if (await subscribe()) await api.updateUser({ daily_email: false })
    shown.value = false // on, or the person said no in the browser's prompt
  } catch {
    failed.value = true
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section v-if="shown" class="push" aria-labelledby="push-title">
    <div class="push__print" :style="{ backgroundImage: `url(${wavesPrint})` }" aria-hidden="true"></div>
    <div class="push__text">
      <h2 id="push-title" class="push__title">{{ t('pushPromptTitle') }}</h2>
      <p>{{ t('pushPromptBody') }}</p>
      <p v-if="failed" class="push__error" role="alert">{{ t('pushFailed') }}</p>
    </div>
    <div class="push__actions">
      <AppButton class="push__go" variant="quiet" shape="sm" :disabled="busy" @click="turnOn">{{ t('pushPromptOn') }}</AppButton>
      <button type="button" class="push__later" @click="notNow">{{ t('installNotNow') }}</button>
    </div>
  </section>
</template>

<style scoped>
.push {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--s-4) var(--s-6);
  padding: var(--s-6);
  /* A red box with light buttons; the install banner it follows is navy. */
  background-color: var(--c-red-solid);
  color: var(--c-on-red);
  border: var(--bw-heavy) solid var(--c-ink);
  box-shadow: var(--shadow-hard);
  position: relative;
  isolation: isolate;
  overflow: hidden;
}
.push__print {
  position: absolute;
  inset: 0;
  z-index: -1;
  /* The crop tiles without a seam (patterns/README.md). */
  background-repeat: repeat;
  background-size: 9rem auto;
  filter: grayscale(1) contrast(1.2);
  mix-blend-mode: multiply;
  opacity: 0.18;
}
.push__go { background-color: var(--c-panel); }
.push__later {
  padding: var(--s-3) var(--s-2);
  font: inherit;
  font-size: var(--t-base);
  color: inherit;
  background: none;
  border: 0;
  text-decoration: underline;
  text-underline-offset: 0.2em;
  cursor: pointer;
}
.push__later:focus-visible { outline: 2px solid var(--c-on-red); outline-offset: 2px; }
.push__text { flex: 1 1 18rem; display: flex; flex-direction: column; gap: var(--s-2); min-width: 0; }
.push__title { margin: 0; font-size: var(--t-lg); color: inherit; }
.push__text p { margin: 0; color: inherit; }
.push__actions { display: flex; gap: var(--s-3); flex-wrap: wrap; }
.push__error { font-weight: var(--w-semi); }
</style>

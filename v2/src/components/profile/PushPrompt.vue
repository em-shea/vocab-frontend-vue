<script setup>
// Once someone is using the installed app, offer daily word notifications
// (Emily, 2026-12-11). Shown only where they can work and haven't been asked
// yet: the app opened from the home screen, push supported, the browser's
// permission still unasked. "Not now" hides it on this device for 30 days.
// Same switch as on Profile settings (lib/push).
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '../AppButton.vue'
import { pushState, isSubscribed, subscribe } from '../../lib/push'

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

onMounted(async () => {
  if (!standalone() || pushState() !== 'ok' || dismissedRecently()) return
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
    await subscribe()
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
    <div class="push__text">
      <h2 id="push-title" class="push__title">{{ t('pushPromptTitle') }}</h2>
      <p>{{ t('pushPromptBody') }}</p>
      <p v-if="failed" class="push__error" role="alert">{{ t('pushFailed') }}</p>
    </div>
    <div class="push__actions">
      <AppButton variant="primary" shape="sm" :disabled="busy" @click="turnOn">{{ t('pushPromptOn') }}</AppButton>
      <button type="button" class="push__later" @click="notNow">{{ t('installNotNow') }}</button>
    </div>
  </section>
</template>

<style scoped>
/* A page notice (light panel, 4px red left edge), not another red card. */
.push {
  display: flex;
  flex-direction: column;
  gap: var(--s-3);
  padding: var(--s-4);
  background-color: var(--c-panel);
  border: var(--bw-hair) solid var(--c-rule);
  border-left: 4px solid var(--c-seal);
}
.push__text { display: flex; flex-direction: column; gap: var(--s-1); }
.push__text p { margin: 0; }
.push__title { font-size: var(--t-md); }
.push__error { color: var(--c-seal); }
.push__actions { display: flex; flex-wrap: wrap; align-items: center; gap: var(--s-4); }
.push__later {
  padding: 0;
  font: inherit;
  color: var(--c-body);
  text-decoration: underline;
  background: none;
  border: 0;
  cursor: pointer;
}
</style>

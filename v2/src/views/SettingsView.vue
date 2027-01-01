<script setup>
import LoadingState from '../components/LoadingState.vue'
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { signInRoute } from '../lib/signInReturn'
import { useI18n } from 'vue-i18n'

import PageShell from '../components/PageShell.vue'
import AppPanel from '../components/AppPanel.vue'
import AppButton from '../components/AppButton.vue'
import BadgeSeal from '../components/BadgeSeal.vue'
import ReadingSettings from '../components/settings/ReadingSettings.vue'
import ListSettings from '../components/settings/ListSettings.vue'
import { allBadges } from '../lib/badges'
import { api } from '../api/client'
import { getSession } from '../api/session'
import { useAuthStore } from '../stores/auth'
import { useHeroesStore } from '../stores/heroes'
import { usePreferencesStore } from '../stores/preferences'
import { nameOptions, namePayload, profileName, NOT_SET } from '../lib/profile'
import { pushState, isSubscribed, subscribe, unsubscribe } from '../lib/push'
import { installMode, standalone } from '../lib/install'

// Settings: everything about the account on one page, opened by the cog in the
// header (2027-01-01; it was a globe menu, Profile settings and Manage lists).
// Reading settings, name, how the daily words arrive, announcements, lists, sign
// out. The old addresses lead here (router), some to a section: emails link to
// /profile-settings#news, and /manage-lists goes to #lists.
//
// A new name is saved as soon as it is chosen (POST /update_user). Only the name
// fields are sent, so the old site's emoji avatar is left untouched.

// The name's pinyin shows here only, and not in 中文 (immersion) mode.
const { t, locale } = useI18n()
const optionLabel = (option) => locale.value === 'cn' ? option.character : `${option.character} ${option.pinyin}`
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const heroes = useHeroesStore()
const prefs = usePreferencesStore()

const user = ref(null)
const status = ref('loading') // loading | ready | error
const choice = ref(NOT_SET)   // the chosen name's characters, or NOT_SET
const save = ref('idle')      // idle | saving | saved | failed

const options = computed(() => nameOptions(user.value))

// Badges live with the heroes (HeroesView). Until heroes are on for this account
// that page isn't linked from anywhere, so they stay here.
const showBadges = computed(() => badges.value.length > 0 && ['ready', 'error'].includes(heroes.status) && !heroes.enabled)
const badges = ref([])
async function loadBadges () {
  try {
    const { data } = await api.progress()
    badges.value = allBadges((data?.data ?? data)?.badges ?? [])
  } catch {
    badges.value = []
  }
}

async function load () {
  status.value = 'loading'
  loadBadges()
  try {
    const { data } = await api.user()
    user.value = data?.data ?? data
    choice.value = profileName(user.value)?.name ?? NOT_SET
    status.value = 'ready'
  } catch {
    status.value = 'error'
  }
}

onMounted(async () => {
  if (!(await getSession())) {
    router.replace(signInRoute(route.fullPath))
    return
  }
  await load()
  scrollToHash()
  if (push.value === 'ok') pushOn.value = await isSubscribed().catch(() => false)
})

// The router looks for a #section before the page has loaded, so go there now.
async function scrollToHash () {
  if (!route.hash || status.value !== 'ready') return
  await nextTick()
  document.getElementById(route.hash.slice(1))?.scrollIntoView({ block: 'start' })
}

function signOut () {
  auth.signOut()
  // Preference changes stay on this device from now on.
  prefs.signedIn = false
  router.push({ name: 'home' })
}

// Daily word notifications, per device (each phone or browser opts in).
const push = ref(pushState())
const pushOn = ref(null) // null until isSubscribed resolves, so the toggle renders at its real state
const pushBusy = ref(false)
const pushError = ref('')

// Where it can't be turned on here, the switch is grayed out with how to get it,
// which mostly means installing the app (Emily, 2027-01-01). Nothing in an
// installed app that can't do push: there is no advice to give.
const pushHelp = computed(() => {
  if (push.value === 'blocked') return 'pushBlocked'
  if (push.value === 'ok' || standalone()) return ''
  return push.value === 'install' || installMode() === 'ios' ? 'pushInstall' : 'pushInstallPhone'
})

async function togglePush (event) {
  const want = event.target.checked
  pushBusy.value = true
  pushError.value = ''
  try {
    if (want) {
      pushOn.value = await subscribe()
      if (!pushOn.value) push.value = pushState()
    } else {
      await unsubscribe()
      pushOn.value = false
    }
  } catch {
    pushError.value = 'pushFailed'
  } finally {
    event.target.checked = pushOn.value
    pushBusy.value = false
  }
}

// The daily word email (vocab /update_user `daily_email`, on unless off).
// Turning on notifications from the app's card switches it off (Emily,
// 2026-12-11); this switch brings it back.
const dailyBusy = ref(false)
const dailyError = ref(false)

async function toggleDaily (event) {
  const want = event.target.checked
  dailyBusy.value = true
  dailyError.value = false
  try {
    await api.updateUser({ daily_email: want })
    user.value = { ...user.value, daily_email: want }
  } catch {
    dailyError.value = true
  } finally {
    event.target.checked = user.value?.daily_email !== false
    dailyBusy.value = false
  }
}

// News about new features (vocab POST /update_user `feature_updates`, on unless
// switched off): the announcement in the daily email and one-off news emails
// (Emily, 2026-12-10). Lists are further down the page.
const newsBusy = ref(false)
const newsError = ref(false)

async function toggleNews (event) {
  const want = event.target.checked
  newsBusy.value = true
  newsError.value = false
  try {
    await api.updateUser({ feature_updates: want })
    user.value = { ...user.value, feature_updates: want }
  } catch {
    newsError.value = true
  } finally {
    event.target.checked = user.value?.feature_updates !== false
    newsBusy.value = false
  }
}

// Only the latest save may report: choosing twice quickly must not let the
// first answer claim the second was saved.
let latest = 0

async function saveName () {
  const mine = ++latest
  const picked = options.value.find((o) => o.character === choice.value) ?? null
  const payload = namePayload(picked)
  save.value = 'saving'
  try {
    await api.updateUser(payload)
    if (mine !== latest) return
    save.value = 'saved'
    user.value = { ...user.value, ...payload }
    // Keep the account record the rest of the site holds in step.
    if (auth.user) auth.user = { ...auth.user, ...payload }
  } catch {
    if (mine !== latest) return
    save.value = 'failed'
  }
}
</script>

<template>
  <PageShell back>
    <h1 class="settings__title">{{ t('settingsTitle') }}</h1>
    <AppPanel class="settings__panel">
      <ReadingSettings class="settings__reading" />

      <LoadingState v-if="status === 'loading'" :label="t('profileLoading')" />

      <div v-else-if="status === 'error'" class="settings__state" role="alert">
        <p>{{ t('profileError') }}</p>
        <AppButton variant="seal" @click="load">{{ t('profileRetry') }}</AppButton>
      </div>

      <form v-else id="account" class="settings__form settings__push" @submit.prevent="saveName">
        <dl class="settings__field">
          <dt class="label">{{ t('email') }}</dt>
          <dd class="settings__email">{{ user.email_address }}</dd>
        </dl>

        <div class="settings__field">
          <label class="label" for="settings-name">{{ t('profileName') }}</label>
          <select
            id="settings-name"
            v-model="choice"
            class="settings__select"
            aria-describedby="settings-save"
            @change="saveName"
          >
            <option :value="NOT_SET">{{ t('profileNameNone') }}</option>
            <option v-for="option in options" :key="option.character" :value="option.character">
              {{ optionLabel(option) }}
            </option>
          </select>
          <!-- Status sits right under the picker, so no empty band before Badges (Emily, 2026-12-11). -->
          <p id="settings-save" class="settings__save" :class="{ 'settings__save--bad': save === 'failed' }" role="status">
          <template v-if="save === 'saving'">{{ t('profileSaving') }}</template>
          <template v-else-if="save === 'saved'">{{ t('profileSaved') }}</template>
          <template v-else-if="save === 'failed'">{{ t('profileSaveFailed') }}</template>
        </p>
          <div v-if="save === 'failed'">
            <AppButton type="submit" variant="quiet" shape="sm">{{ t('profileSaveRetry') }}</AppButton>
          </div>
        </div>
      </form>

      <!-- One section for how the daily words arrive: email and this device's
           notifications side by side (Emily, 2026-12-11). -->
      <div v-if="status === 'ready'" id="daily-words" class="settings__field settings__push">
        <h2 class="label">{{ t('dailyWordsHeading') }}</h2>
        <label class="settings__switch">
          <input type="checkbox" role="switch" :checked="user.daily_email !== false" :disabled="dailyBusy" @change="toggleDaily">
          <span>{{ t('dailyEmailToggle') }}</span>
        </label>
        <p v-if="dailyError" class="settings__save settings__save--bad" role="alert">{{ t('newsFailed') }}</p>
        <label v-if="push === 'ok' && pushOn !== null" class="settings__switch">
          <input type="checkbox" role="switch" :checked="pushOn" :disabled="pushBusy" @change="togglePush">
          <span>{{ t('pushToggle') }}</span>
        </label>
        <template v-else-if="pushHelp">
          <label class="settings__switch settings__switch--off">
            <input type="checkbox" role="switch" disabled aria-describedby="push-help">
            <span>{{ t(push === 'blocked' ? 'pushToggle' : 'pushInApp') }}</span>
          </label>
          <p id="push-help" class="settings__hint">{{ t(pushHelp) }}</p>
        </template>
        <p v-if="pushError" class="settings__save settings__save--bad" role="alert">{{ t(pushError) }}</p>
      </div>

      <div v-if="status === 'ready'" id="news" class="settings__field settings__push">
        <h2 class="label">{{ t('newsHeading') }}</h2>
        <label class="settings__switch">
          <input type="checkbox" role="switch" :checked="user.feature_updates !== false" :disabled="newsBusy" @change="toggleNews">
          <span>{{ t('newsToggle') }}</span>
        </label>
        <p v-if="newsError" class="settings__save settings__save--bad" role="alert">{{ t('newsFailed') }}</p>
      </div>
      <div v-if="status === 'ready' && showBadges" class="settings__field settings__push">
        <h2 id="settings-badges" class="label">{{ t('profileBadges') }}</h2>
        <ul class="settings__badges" aria-labelledby="settings-badges">
          <li v-for="id in badges" :key="id"><BadgeSeal :id="id" /></li>
        </ul>
      </div>
    </AppPanel>

    <template v-if="status === 'ready'">
      <ListSettings id="lists" class="settings__lists" :user="user" />
      <AppButton class="settings__out" variant="quiet" @click="signOut">{{ t('profileSignOut') }}</AppButton>
    </template>
  </PageShell>
</template>

<style scoped>
.settings__title { font-size: var(--t-2xl); }
/* Clear of the sticky header when a link leads to a section. */
.settings__push, .settings__lists { scroll-margin-top: var(--s-24); }
.settings__lists { margin-top: var(--s-6); }
.settings__out { align-self: flex-start; margin-top: var(--s-6); }

.settings__state {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--s-4);
  color: var(--c-body);
}

.settings__form { display: flex; flex-direction: column; gap: var(--s-6); }
.settings__badges { display: flex; flex-wrap: wrap; gap: var(--s-3) 0; margin: 0 0 0 calc(-1 * var(--s-3)); padding: 0; list-style: none; }
.settings__badges li:first-child :deep(.badge__why) { left: var(--s-3); transform: none; }
.settings__field { display: flex; flex-direction: column; gap: var(--s-2); min-width: 0; }

.settings__field:is(dl) { margin: 0; }
.settings__email { margin: 0; color: var(--c-ink); overflow-wrap: anywhere; }

.settings__select {
  padding: var(--s-3);
  font-family: var(--f-ui);
  font-size: var(--t-body);
  color: var(--c-ink);
  background-color: var(--c-raised);
  border: var(--bw-rule) solid var(--c-ink);
  border-radius: var(--r-sm);
  min-width: 0;
}

.settings__save { margin: 0; font-size: var(--t-base); font-weight: var(--w-semi); color: var(--c-seal); }
.settings__save--bad { color: var(--c-red); font-weight: var(--w-body); }

.settings__push { padding-top: var(--s-6); border-top: var(--bw-rule) solid var(--c-rule); }
.settings__push h2 { margin: 0 0 var(--s-1); }
.settings__panel, .settings__reading { gap: var(--s-6); }
.settings__hint { margin: 0; font-size: var(--t-base); color: var(--c-body); }

.settings__switch { display: flex; align-items: center; gap: var(--s-3); color: var(--c-ink); cursor: pointer; }
.settings__switch--off { color: var(--c-muted); cursor: default; }
.settings__switch--off input { cursor: default; }
.settings__switch input {
  appearance: none;
  flex: none;
  width: 2.75rem;
  height: 1.5rem;
  margin: 0;
  border-radius: 999px;
  background: var(--c-muted);
  position: relative;
  cursor: pointer;
  transition: background-color 0.15s;
}
.settings__switch input::after {
  content: '';
  position: absolute;
  top: 0.1875rem;
  left: 0.1875rem;
  width: 1.125rem;
  height: 1.125rem;
  border-radius: 50%;
  background: var(--c-raised);
  transition: transform 0.15s;
}
.settings__switch input:checked { background: var(--c-red-solid); }
.settings__switch input:checked::after { transform: translateX(1.25rem); }
.settings__switch input:focus-visible { outline: 2px solid var(--c-ink); outline-offset: 2px; }
.settings__switch input:disabled { opacity: 0.6; }
@media (prefers-reduced-motion: reduce) {
  .settings__switch input, .settings__switch input::after { transition: none; }
}
</style>

<script setup>
import LoadingState from '../components/LoadingState.vue'
import { useListLabel } from '../lib/listLabel'
import { setFor as listSetFor, withSetMarks } from '../lib/listSets'
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { signInRoute } from '../lib/signInReturn'
import { useI18n } from 'vue-i18n'

import PageShell from '../components/PageShell.vue'
import AppButton from '../components/AppButton.vue'
import SectionHead from '../components/SectionHead.vue'
import ProfileHeader from '../components/profile/ProfileHeader.vue'
import ProfileWords from '../components/profile/ProfileWords.vue'
import InstallPrompt from '../components/profile/InstallPrompt.vue'
import PushPrompt from '../components/profile/PushPrompt.vue'
import HeroProgress from '../components/heroes/HeroProgress.vue'
import HeroesBanner from '../components/heroes/HeroesBanner.vue'
import { bannerDue } from '../lib/heroesBanner'
import { canReplay } from '../lib/heroes'
import { useHeroesStore } from '../stores/heroes'
import StreakCard from '../components/profile/StreakCard.vue'
import FirstSteps from '../components/profile/FirstSteps.vue'
import { firstSteps } from '../lib/firstSteps'
import { hasFinishedTask } from '../lib/install'
import { SENTENCES_ENABLED, WRITING_ENABLED } from '../featureFlags'
import { api } from '../api/client'
import { getSession } from '../api/session'
import { useVocabListsStore } from '../stores/vocabLists'
import { latestWords, quizHistory, wordProgress } from '../lib/profile'

// The signed-in learner's page: who they are, today's word from each list
// they take, and their quizzes. Where sign-in lands.
//
// Two requests, so a failure in one does not blank the other:
//   GET /user_activity  the user record, subscriptions, and ten days of words
//                       and quizzes (vocab: get_user_activity/app.py)
//   GET /quizzes        every quiz saved in the past week (get_quiz_results)
//
// The rules are in lib/profile.js; this file only loads and lays out.

const { t, locale } = useI18n()
const listLabel = useListLabel()
const route = useRoute()
const router = useRouter()
const lists = useVocabListsStore()
const heroes = useHeroesStore()

const user = ref(null)

// The one-time launch banner; ?heroes-banner=1 plays it again on staging.
const previewBanner = canReplay && 'heroes-banner' in route.query
const bannerClosed = ref(false)
const banner = computed(() => !bannerClosed.value && status.value === 'ready' &&
  ((previewBanner && heroes.enabled) || bannerDue({ heroes: heroes.body, user: user.value })))
// What heroes are, until the first one is met; the banner says it while it shows.
const explain = computed(() => !banner.value && !(heroes.body?.heroes ?? []).some((h) => h.opened))
const status = ref('loading') // loading | ready | error
const quizzes = ref([])
const quizStatus = ref('loading') // loading | ready | error

async function load () {
  status.value = 'loading'
  try {
    const { data } = await api.userActivity()
    user.value = data?.data ?? data
    status.value = 'ready'
  } catch {
    status.value = 'error'
  }
}

// The streak and badges (GET /progress). Loaded on its
// own so a slow or failed answer never holds up the rest of the page.
const progressBody = ref(null)
const progressStatus = ref('loading')
async function loadProgress () {
  progressStatus.value = 'loading'
  try {
    const { data } = await api.progress()
    progressBody.value = data?.data ?? data
    progressStatus.value = 'ready'
  } catch {
    progressStatus.value = 'error'
  }
}

async function loadQuizzes () {
  quizStatus.value = 'loading'
  try {
    // The handler reads date_range from a request body, which a GET cannot
    // carry, so it always answers with the past seven days.
    const { data } = await api.quizzes(7)
    quizzes.value = quizHistory(data?.data ?? [])
    quizStatus.value = 'ready'
  } catch {
    quizStatus.value = 'error'
  }
}

onMounted(async () => {
  // As the old screen did, a signed-out visitor is sent to sign in, which
  // brings them back here once the emailed link is followed.
  if (!(await getSession())) {
    router.replace(signInRoute(route.fullPath))
    return
  }
  lists.load()
  loadProgress()
  // A new day or practice on another device may have moved the bar.
  heroes.load()
  await Promise.all([load(), loadQuizzes()])
  scrollToHash()
})

// The router scrolls to a #hash on arrival, before the page has loaded, so
// there is nothing to scroll to yet. Once it has, go there: the daily
// notification opens /profile#today, today's words (Emily, 2026-11-27).
async function scrollToHash () {
  if (!route.hash || status.value !== 'ready') return
  await nextTick()
  document.querySelector(route.hash)?.scrollIntoView({ block: 'start' })
}

const subscriptions = computed(() => user.value?.subscriptions ?? [])
const words = computed(() => latestWords(user.value?.activity, subscriptions.value))
// Each word invites a quiz, a sentence and stroke order; the cards tick them
// off. The Quizzes, Sentences and Stroke order boxes beside them were dropped
// (Emily, 2026-11-30): the word cards and Getting started cover them.
const progress = computed(() => wordProgress(words.value, quizzes.value, user.value?.activity))

// First steps for a new learner (Emily, 2026-11-30, profile step dropped
// 2026-12-10): each kind of practice. Ticks come from the badges on GET /progress.
const steps = computed(() => firstSteps({
  user: user.value,
  badges: progressBody.value?.badges,
  quizzes: quizzes.value,
  sentencesOn: SENTENCES_ENABLED,
  writingOn: WRITING_ENABLED
}))

// Ask to install only once something has been finished (Emily, 2026-11-24).
const finishedSomething = computed(() => hasFinishedTask(quizzes.value, user.value?.activity))

// When someone's lists are in both character sets, each list name says which
// it is in: "HSK Level 1 简", "HSK Level 3 繁", or "简 繁" for a list taken in
// both (Emily, 2026-11-22). With only one set in use, names stay plain.
// Rules in lib/listSets.js.
// A card follows its list's character set, not the site setting (Emily,
// 2026-11-22); a list taken in both sets follows the menu.
const setFor = (id) => listSetFor(subscriptions.value, id)

const listName = (id) => withSetMarks(subscriptions.value, id, listLabel(rawListName(id)))

function rawListName (id) {
  return lists.byId(id)?.list_name ??
    subscriptions.value.find((s) => s.list_id === id)?.list_name ??
    t('profileListFallback')
}

</script>

<template>
  <PageShell width="wide">
    <div class="profile">
      <LoadingState v-if="status === 'loading'" :label="t('profileLoading')" />

      <div v-else-if="status === 'error'" class="profile__state" role="alert">
        <h1 class="profile__title">{{ t('profileTitle') }}</h1>
        <p>{{ t('profileError') }}</p>
        <AppButton variant="primary" @click="load">{{ t('profileRetry') }}</AppButton>
      </div>

      <template v-else>
        <!-- Name card, streak, then the install prompt when it shows. -->
        <div class="profile__head">
          <HeroesBanner v-if="banner" :preview="previewBanner" @close="bannerClosed = true" />
          <ProfileHeader :user="user" />
          <!-- The streak right under the name card (Emily, 2026-11-24). -->
          <StreakCard v-if="progressBody?.streak" :streak="progressBody.streak" />
          <InstallPrompt :ready="finishedSomething" />
          <PushPrompt />
        </div>
        <!-- Getting started: under the streak on a phone, beside today's word on
             a wide screen (Emily, 2026-11-30), then the heroes (Emily, 2026-12-26).
             Empty when hidden or done and heroes are off. -->
        <div class="profile__steps">
          <FirstSteps v-if="progressStatus !== 'loading'" :steps="steps" :badges="progressBody?.badges ?? []" />
          <section v-if="heroes.enabled" class="profile__heroes" aria-labelledby="profile-heroes-title">
            <!-- The heading is the way to the gallery (2027-01-01). -->
            <SectionHead><RouterLink id="profile-heroes-title" class="profile__gallery" :to="{ name: 'heroes' }">{{ t('heroesHeading') }}<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M5.5 2.5 11 8l-5.5 5.5" /></svg></RouterLink></SectionHead>
            <p v-if="explain" class="profile__explain">{{ t('heroesExplain') }}{{ locale === 'cn' ? '' : ' ' }}<RouterLink :to="{ name: 'heroes' }">{{ t('heroesExplainLink') }}</RouterLink></p>
            <HeroProgress collection heading="h3" />
          </section>
        </div>
        <div class="profile__words">
          <ProfileWords :progress="progress" :has-lists="subscriptions.length > 0" :list-name="listName" :set-for="setFor" />
        </div>
      </template>
    </div>
  </PageShell>
</template>

<style scoped>
/* The name card (with the account links) on top; then, on a phone, Getting
   started, heroes and words in turn, and on a wide screen words on the left. */
.profile {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  grid-template-areas: 'head' 'steps' 'words';
  gap: var(--s-12);
  width: 100%;
  max-width: 64rem;
  margin-inline: auto;
}
.profile__head { grid-area: head; display: flex; flex-direction: column; gap: var(--s-8); min-width: 0; }
.profile__heroes { display: flex; flex-direction: column; gap: var(--s-4); min-width: 0; }
/* The arrow shows the heading leads somewhere. */
.profile__gallery { display: inline-flex; align-items: center; gap: 0.3em; color: inherit; text-decoration: none; }
.profile__explain { margin: 0; color: var(--c-body); }
.profile__gallery:hover { text-decoration: underline; text-decoration-thickness: 3px; text-underline-offset: 5px; }
.profile__gallery svg { position: relative; top: 0.08em; width: 0.6em; height: 0.6em; fill: none; stroke: var(--c-red); stroke-width: 2.8; stroke-linecap: square; }
.profile__words { grid-area: words; display: flex; flex-direction: column; gap: var(--s-12); min-width: 0; }
.profile__steps { grid-area: steps; display: flex; flex-direction: column; gap: var(--s-12); min-width: 0; align-self: start; }
/* Nothing to show: out of the grid, so it leaves no gap (comments count as empty). */
.profile__steps:empty { display: none; }
.profile:has(> .profile__steps:empty) { grid-template-areas: 'head' 'words'; }
/* Profile cards: a dark thin border and no shadow; only the streak card keeps
   the heavy border and shadow, so it stands out (Emily, 2026-11-24). */
.profile__words :deep(.word) { border: var(--bw-rule) solid var(--c-ink); border-radius: 0; box-shadow: none; }

@media (min-width: 860px) {
  .profile__steps { gap: var(--s-8); }
  .profile {
    grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr);
    /* Getting started and the heroes beside today's words (Emily, 2026-11-30). */
    grid-template-areas: 'head head' 'words steps';
    column-gap: var(--s-8);
    row-gap: var(--s-8);
  }
  /* Neither to show: today's words take the full width. */
  .profile:has(> .profile__steps:empty) { grid-template-columns: minmax(0, 1fr); }
  .profile__words :deep(.word__definition) { max-width: none; } /* its rule runs the card's width */
}


.profile__state {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--s-4);
  padding: var(--s-8) 0;
  color: var(--c-body);
}
.profile__title { font-size: var(--t-xl); }
</style>

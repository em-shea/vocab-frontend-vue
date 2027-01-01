<script setup>
import LoadingState from '../components/LoadingState.vue'
import { useListLabel } from '../lib/listLabel'
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import HeroProgress from '../components/heroes/HeroProgress.vue'
import { useHeroesStore } from '../stores/heroes'
import { useI18n } from 'vue-i18n'

import PageShell from '../components/PageShell.vue'
import AppButton from '../components/AppButton.vue'
import QuizSettings from '../components/quiz/QuizSettings.vue'
import QuizQuestion from '../components/quiz/QuizQuestion.vue'
import QuizResults from '../components/quiz/QuizResults.vue'
import { api } from '../api/client'
import { getSession } from '../api/session'
import { signInRoute } from '../lib/signInReturn'
import { subscribedLists, chooseList, storedList, storeList } from '../lib/activeList'
import { withSetMarks } from '../lib/listSets'
import { useVocabListsStore } from '../stores/vocabLists'
import { usePreferencesStore } from '../stores/preferences'
import { useAuthStore } from '../stores/auth'
import { RANGES, LENGTHS, DEFAULTS, uniqueWords, canQuiz, makeQuestion, resultsPayload, savedSettings, settingsPayload } from '../lib/quiz'
import { quizWritingOn, setQuizWriting } from '../lib/writing'

// A multiple-choice quiz on the words a list was sent recently.
//
// The settings live in the URL with the Vue 2 app's parameter names
// (?list_id=…&date_range=…&ques=…), because the daily email links here and
// people bookmark a favourite quiz. ?char= is handled site-wide in App.vue.
// Signed in, the last settings chosen are kept on the account and used when the
// link doesn't say otherwise (Emily, 2026-12-29).
//
// The question rules are in lib/quiz.js; this file only runs the session.
//
// Signed in, only subscribed lists can be quizzed, picked at the top of the
// page when there are several (lib/activeList.js, Emily 2026-11-29). Signed
// out, every list can be picked, and the results panel offers sign-in to keep
// the score.

const { t } = useI18n()
const listLabel = useListLabel()
const route = useRoute()
const router = useRouter()
const lists = useVocabListsStore()
const prefs = usePreferencesStore()
const auth = useAuthStore()
// Practice can bring a new hero, so the hero bar is refreshed after each save.
const heroes = useHeroesStore()

const HSK1 = '1ebcad3f-5dfd-6bfe-bda4-acde48001122'

const listId = ref(HSK1)
const range = ref(DEFAULTS.range)
const length = ref(DEFAULTS.length)
// Writing questions, on unless turned off in settings (saved on this device,
// and on the account when signed in).
const writing = ref(quizWritingOn())

// Signed in: the learner's subscriptions (null when signed out).
const subscriptions = ref(null)
const myLists = computed(() => subscriptions.value ? subscribedLists(subscriptions.value) : lists.all)

const words = ref([])
const status = ref('loading') // loading | error | no-lists | too-few | asking | done
const settingsOpen = ref(false)

const question = ref(null)
const number = ref(1)
const answers = ref([])
const save = ref('signed-out') // signed-out | saving | saved | failed
const results = ref(null)

let latest = 0

async function load () {
  const mine = ++latest
  status.value = 'loading'
  try {
    const { data } = await api.reviewWords({ listId: listId.value, dateRange: range.value })
    if (mine !== latest) return
    words.value = uniqueWords(data?.[listId.value] ?? [])
    start()
  } catch {
    if (mine !== latest) return
    words.value = []
    status.value = 'error'
  }
}

function start () {
  number.value = 1
  answers.value = []
  save.value = 'signed-out'
  if (!canQuiz(words.value)) {
    status.value = 'too-few'
    return
  }
  question.value = makeQuestion(words.value, { characterSet: prefs.characterSet, writing: writing.value })
  status.value = 'asking'
}

function record ({ chosen, correct }) {
  answers.value.push({ answer: question.value.answer, chosen, correct, type: question.value.type })
}

async function next () {
  if (number.value < length.value) {
    number.value++
    question.value = makeQuestion(words.value, { previous: question.value.answer, characterSet: prefs.characterSet, writing: writing.value })
    return
  }
  status.value = 'done'
  await nextTick()
  results.value?.$el?.querySelector('h2')?.focus()
  submit()
}

async function submit () {
  if (!auth.signedIn) {
    save.value = 'signed-out'
    return
  }
  save.value = 'saving'
  try {
    await api.saveQuiz(resultsPayload({
      listId: listId.value,
      characterSet: prefs.characterSet,
      range: range.value,
      length: length.value,
      answers: answers.value
    }))
    save.value = 'saved'
    if (heroes.enabled) heroes.load()
  } catch {
    save.value = 'failed'
  }
}

function syncUrl () {
  const query = { ...route.query, list_id: listId.value, date_range: String(range.value), ques: String(length.value) }
  if (['list_id', 'date_range', 'ques'].every((k) => route.query[k] === query[k])) return
  router.replace({ query })
}

// Signed in: onto the account. If that fails the quiz still starts as chosen.
async function keepSettings (choice) {
  if (!auth.signedIn) return
  const payload = settingsPayload(choice)
  if (auth.user) auth.user = { ...auth.user, ...payload }
  try {
    await api.updateUser(payload)
  } catch (err) {
    console.warn('Could not save your quiz settings to your account.', err)
  }
}

function applySettings (choice) {
  settingsOpen.value = false
  const sameWords = choice.listId === listId.value && choice.range === range.value
  if (choice.listId !== listId.value) storeList(choice.listId)
  listId.value = choice.listId
  range.value = choice.range
  length.value = choice.length
  writing.value = choice.writing
  setQuizWriting(choice.writing)
  keepSettings(choice)
  syncUrl()
  if (sameWords && words.value.length) start()
  else load()
}

onMounted(async () => {
  // Anything unrecognised in a link keeps the default rather than sending a
  // nonsense request.
  const wantedRange = Number(route.query.date_range)
  if (RANGES.includes(wantedRange)) range.value = wantedRange
  const wantedLength = Number(route.query.ques)
  if (LENGTHS.includes(wantedLength)) length.value = wantedLength

  const wantedList = typeof route.query.list_id === 'string' ? route.query.list_id : null
  let saved = {}
  const [, session] = await Promise.all([lists.load(), getSession()])
  if (session) {
    try {
      // App.vue may still be loading the user, so don't wait on the store.
      const res = auth.user ?? (await api.user()).data
      const user = res?.data ?? res
      subscriptions.value = user?.subscriptions ?? []
      saved = savedSettings(user)
    } catch {
      status.value = 'error'
      return
    }
  }

  if (!RANGES.includes(wantedRange)) range.value = saved.range ?? range.value
  if (!LENGTHS.includes(wantedLength)) length.value = saved.length ?? length.value
  if (saved.writing !== undefined) writing.value = saved.writing

  if (subscriptions.value) {
    // The list last used on this device comes before the account's: Sentences and
    // Stroke order share it.
    const chosen = chooseList(myLists.value, { wanted: wantedList, stored: storedList() ?? saved.listId })
    if (!chosen) {
      status.value = 'no-lists'
      return
    }
    listId.value = chosen
    storeList(chosen)
  } else {
    const chosen = chooseList(lists.all, { wanted: wantedList, stored: storedList() })
    if (chosen) listId.value = chosen
  }

  syncUrl()
  await load()
})

const nameOf = (id) => withSetMarks(subscriptions.value, id, listLabel(
  lists.byId(id)?.list_name ?? myLists.value.find((l) => l.list_id === id)?.list_name ?? ''))
const pickerLists = computed(() => myLists.value.map((l) => ({ list_id: l.list_id, name: nameOf(l.list_id) })))
const listName = computed(() => listLabel(lists.byId(listId.value)?.list_name ??
  myLists.value.find((l) => l.list_id === listId.value)?.list_name ?? ''))
const correctCount = computed(() => answers.value.filter((a) => a.correct).length)
// Fills as questions are answered, so the last answer completes the bar.
const progress = computed(() => Math.round((answers.value.length / length.value) * 100))
const signedOutShown = computed(() => subscriptions.value === null && status.value !== 'loading')
const reviewLink = computed(() => ({ name: 'review', query: { list_id: listId.value } }))
</script>

<template>
  <PageShell width="wide" fit>
    <div class="quiz">
      <div v-if="status !== 'no-lists'" class="quiz__intro">
        <div class="quiz__top">
          <h1 class="quiz__title">{{ listName ? t('quizTitle', { list: listName }) : t('navQuiz') }}</h1>
          <!-- Settings, out of the way on the right rather than a button under the
               heading: the screen had too many calls to action (2027-01-01). -->
          <button type="button" class="quiz__settings" :aria-label="t('quizSettings')" :title="t('quizSettings')"
            :aria-expanded="settingsOpen" @click="settingsOpen = !settingsOpen">
            <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="square" aria-hidden="true" focusable="false">
              <path d="M4 7h7M17 7h3M4 17h3M13 17h7" /><path d="M11.5 4.5h5v5h-5zM7.5 14.5h5v5h-5z" />
            </svg>
          </button>
        </div>
        <!-- The current settings under the heading (Emily, 2026-11-28). -->
        <p class="quiz__summary">{{ t('quizSummary', { days: range, n: length }) }}</p>
        <!-- Signed out: results need an account (Emily, 2026-11-29). -->
        <p v-if="signedOutShown" class="quiz__signin">
          <i18n-t keypath="quizSignInNote" tag="span" scope="global">
            <template #link><RouterLink :to="signInRoute(route.fullPath)">{{ t('quizSignInNoteLink') }}</RouterLink></template>
          </i18n-t>
        </p>
      </div>

      <QuizSettings
        v-if="settingsOpen"
        :lists="pickerLists"
        :list-id="listId"
        :range="range"
        :length="length"
        :writing="writing"
        @start="applySettings"
        @cancel="settingsOpen = false"
      />

      <LoadingState v-if="status === 'loading'" :label="t('quizLoading')" />

      <div v-else-if="status === 'error'" class="quiz__state" role="alert">
        <p>{{ t('quizError') }}</p>
        <AppButton variant="seal" @click="load">{{ t('quizRetry') }}</AppButton>
      </div>

      <div v-else-if="status === 'no-lists'" class="quiz__state">
        <h1 class="quiz__title">{{ t('navQuiz') }}</h1>
        <p>{{ t('profileNoLists') }}</p>
        <AppButton as="RouterLink" :to="{ name: 'settings', hash: '#lists' }" variant="seal">{{ t('profileManageLists') }}</AppButton>
      </div>

      <p v-else-if="status === 'too-few'" class="quiz__state" role="status">{{ t('quizTooFew') }}</p>

      <template v-else-if="status === 'asking'">
        <div class="quiz__progress">
          <p class="meta">{{ t('quizProgress', { n: number, total: length }) }}</p>
          <div
            class="quiz__bar"
            role="progressbar"
            :aria-valuenow="progress"
            aria-valuemin="0"
            aria-valuemax="100"
            :aria-label="t('quizProgress', { n: number, total: length })"
          >
            <span :style="{ width: `${progress}%` }" />
          </div>
        </div>
        <QuizQuestion
          :question="question"
          :last="number === length"
          @answer="record"
          @next="next"
        />
      </template>

      <QuizResults
        v-else-if="status === 'done'"
        ref="results"
        :correct="correctCount"
        :total="length"
        :save="save"
        :review-link="reviewLink"
        @again="start"
        @retry-save="submit"
      />
      <HeroProgress v-if="status === 'done' && save === 'saved'" collection single />
    </div>
  </PageShell>
</template>

<style scoped>
.quiz { display: flex; flex-direction: column; gap: var(--s-6); width: 100%; max-width: 46rem; margin-inline: auto; }

.quiz__intro { display: flex; flex-direction: column; align-items: flex-start; gap: var(--s-2); }
.quiz__title { font-size: var(--t-xl); }
.quiz__summary { margin: 0; color: var(--c-muted); font-size: var(--t-base); }
.quiz__top { display: flex; align-items: flex-start; justify-content: space-between; gap: var(--s-4); width: 100%; }
.quiz__settings { flex: none; display: grid; place-items: center; width: 2.75rem; height: 2.75rem; margin: calc(-1 * var(--s-1)) 0; padding: 0; color: var(--c-ink); background: none; border: var(--bw-hair) solid var(--c-rule); cursor: pointer; }
.quiz__settings:hover, .quiz__settings[aria-expanded='true'] { border-color: var(--c-ink); }
.quiz__settings[aria-expanded='true'] { background-color: var(--c-panel); }
.quiz__signin { margin: var(--s-2) 0 0; padding: var(--s-2) var(--s-4); font-size: var(--t-base); background-color: var(--c-panel); border-left: 4px solid var(--c-red-solid); }
.quiz__signin a { color: var(--c-red); font-weight: 600; }
.quiz__signin { align-self: flex-start; }

.quiz__state {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--s-4);
  padding: var(--s-8) 0;
  color: var(--c-body);
}

.quiz__progress { display: flex; flex-direction: column; gap: var(--s-2); }
.quiz__bar {
  height: 0.75rem;
  background-color: var(--c-sunk);
  border: var(--bw-rule) solid var(--c-ink);
}
.quiz__bar > span {
  display: block;
  height: 100%;
  background-color: var(--c-red-solid);
  transition: width 200ms ease-out;
}
@media (prefers-reduced-motion: reduce) {
  .quiz__bar > span { transition: none; }
}
</style>

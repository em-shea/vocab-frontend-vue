<script setup>
import LoadingState from '../components/LoadingState.vue'
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { useHeroesStore } from '../stores/heroes'
import { signInRoute } from '../lib/signInReturn'

import PageShell from '../components/PageShell.vue'
import AppButton from '../components/AppButton.vue'
import TaskBox from '../components/TaskBox.vue'
import CharacterPractice from '../components/write/CharacterPractice.vue'
import ListPicker from '../components/ListPicker.vue'
import { subscribedLists, chooseList, storedList, storeList } from '../lib/activeList'
import { api } from '../api/client'
import { getSession } from '../api/session'
import { usePreferencesStore } from '../stores/preferences'
import { activityFrom, recentDays, todayKey, dayName } from '../lib/sentences'
import { charactersOf, writingPayload, combineResults, gradeOf, testUnlocked, unlockTest } from '../lib/writing'
import { useListLabel } from '../lib/listLabel'
import { isTraditionalFor, withSetMarks } from '../lib/listSets'
import { useDefinition } from '../lib/cnDefinitions'
import { useGuestWords } from '../lib/guestWords'

// Handwriting practice (Emily, 2026-11-23): write each character of a word
// stroke by stroke. Words from the last 10 days, like Sentences (Emily,
// 2026-12-29); the newest day's are open, earlier ones open with a tap. A word counts once all its characters are written;
// that is saved (POST /writing) and ticks off the Writing task on the profile.
// Behind WRITING_ENABLED (featureFlags.js, router). Signed-out visitors pick
// any list and practise its latest words; nothing is saved.
//
// Learn and Test (Emily, 2026-11-28): each word has the two as drop-downs,
// one open at a time, so the outlined Learn boxes never sit beside a Test.
// Test can be opened any time. Learn is open first until the learner finishes
// their first word; then Test opens and is the default on this device. Test
// boxes are blank and graded (lib/writing.js). Finishing a word in either
// counts as the day's practice.

const { t, locale } = useI18n()
const route = useRoute()
const router = useRouter()
// Practice can bring a new hero, so the hero bar is refreshed after each save.
const heroes = useHeroesStore()
const prefs = usePreferencesStore()
const listLabel = useListLabel()
const definitionOf = useDefinition()

const status = ref('loading') // loading | signed-out | error | ready
const days = ref([]) // [{ date, words }], newest first
const today = ref(null)
const subscriptions = ref([])
const written = reactive({}) // key -> Set of characters written this visit
const saved = reactive({}) // key -> idle | saving | saved | failed
const tests = reactive({}) // key -> { char: result } for this visit's test
const learned = reactive({}) // key -> { char: result } for this visit's Learn
const testRun = reactive({}) // key -> run number, to reset a word's test boxes

const unlocked = ref(testUnlocked())
const open = reactive({}) // key -> learn | test | ''
// Every word opens on Learn; Test is one tap or the "Now test your memory"
// button away (Emily, 2026-12-11).
// Earlier days' words stay closed until asked for: ten days of boxes is a long
// page and a lot of stroke data.
const openFor = (entry) => open[keyOf(entry)] ?? (entry.date_sent === shownDays.value[0]?.date || status.value === 'signed-out' ? 'learn' : '')
const setMode = (entry, section) => { open[keyOf(entry)] = section }

// One subscribed list at a time, picked at the top (lib/activeList.js).
const listId = ref(null)
const pickerLists = computed(() => subscribedLists(subscriptions.value).map((l) => ({ list_id: l.list_id, name: listName(l.list_id) })))
function pickList (id) {
  listId.value = id
  storeList(id)
  if (route.query.list_id !== id) router.replace({ query: { ...route.query, list_id: id } })
}
const guest = useGuestWords()
const guestLists = computed(() => guest.lists.all.map((l) => ({ list_id: l.list_id, name: listLabel(l.list_name) })))
// Signed out, one group with no heading: the list's latest words.
const shownDays = computed(() => (status.value === 'signed-out'
  ? [{ date: '', words: guest.words.value }]
  : days.value.map((day) => ({ ...day, words: day.words.filter((e) => e.list_id === listId.value) })))
  .filter((day) => day.words.length))
const dayDone = (day) => day.words.every((e) => saved[keyOf(e)] === 'saved')
const dayLabel = (date) => (date === today.value ? t('sentencesToday') : dayName(date, locale.value))

const keyOf = (entry) => `${entry.date_sent}|${entry.list_id}|${entry.word.word_id ?? entry.word.simplified}`

// Like the profile's cards: a word follows its list's character set when the
// list is taken in one set, otherwise the site setting.
// Rules in lib/listSets.js.
const traditionalFor = (listId) => isTraditionalFor(subscriptions.value, listId, prefs.isTraditional)
const charsOf = (entry) => charactersOf(entry.word, traditionalFor(entry.list_id))
// 简 / 繁 after the name when the lists span both sets, as on the profile.
const listName = (id) => withSetMarks(subscriptions.value, id, listLabel(subscriptions.value.find((s) => s.list_id === id)?.list_name ?? ''))

// Box size: fits two side by side on a phone.
const width = ref(typeof window === 'undefined' ? 1024 : window.innerWidth)
const onResize = () => { width.value = window.innerWidth }
// Narrower on phones now each word is a padded card (Emily, 2026-11-28).
const boxSize = computed(() => (width.value < 480 ? Math.floor((width.value - 88) / 2) : 200))

async function load () {
  status.value = 'loading'
  if (!(await getSession())) {
    status.value = 'signed-out'
    // Signed out, always start in Learn: the device's unlock may come from
    // someone's account, and a visitor's own unlock is not kept.
    unlocked.value = false
    guest.start()
    return
  }
  try {
    const res = await api.userActivity()
    const body = res.data?.activity ? res.data : (res.data?.data ?? {})
    subscriptions.value = body.subscriptions ?? []
    const activity = activityFrom(res.data)
    today.value = todayKey(activity)
    days.value = recentDays(activity)
    listId.value = chooseList(subscribedLists(subscriptions.value), { wanted: route.query.list_id, stored: storedList() })
    if (listId.value) storeList(listId.value)
    for (const entry of days.value.flatMap((day) => day.words)) {
      written[keyOf(entry)] = new Set()
      saved[keyOf(entry)] = entry.written ? 'saved' : 'idle'
    }
    status.value = 'ready'
  } catch {
    status.value = 'error'
  }
}

async function save (entry) {
  const key = keyOf(entry)
  saved[key] = 'saving'
  try {
    await api.saveWriting(writingPayload(entry, traditionalFor(entry.list_id) ? 'traditional' : 'simplified'))
    saved[key] = 'saved'
    if (heroes.enabled) heroes.load()
  } catch {
    saved[key] = 'failed'
  }
}

function charDone (entry, char, result) {
  const key = keyOf(entry)
  written[key] ||= new Set()
  written[key].add(char)
  if (result) learned[key] = { ...(learned[key] ?? {}), [char]: result }
  if (!charsOf(entry).every((c) => written[key].has(c))) return
  finish(entry)
  // Finishing a word in Learn unlocks Test, but stays on Learn: the score
  // shows first, with a "Now test yourself" button below (Emily, 2026-12-09).
  if (!unlocked.value) {
    unlocked.value = true
    if (status.value === 'ready') unlockTest()
  }
}

/** The word's Learn score once every character is written, else null. */
function learnScoreFor (entry) {
  const results = learned[keyOf(entry)]
  if (!results || !charsOf(entry).every((c) => results[c])) return null
  const total = combineResults(charsOf(entry).map((c) => results[c]))
  return { ...gradeOf(total), ...total }
}

// Praise for doing well in a Test (80% or more, the quiz's pass mark); below
// that the score stands alone (Emily, 2026-12-29). In Chinese in
// both languages, for fun (Emily, 2026-12-29).
const praiseFor = (entry) => {
  const { passed, grade } = gradeFor(entry) ?? {}
  return passed ? t(`writePraise_${grade}`) : ''
}

function openTest (entry) {
  open[keyOf(entry)] = 'test'
  // Focus the Test switch so keyboard and screen reader users follow.
  setTimeout(() => document.getElementById(`toggle-test-${keyOf(entry)}`)?.focus(), 0)
}

function testDone (entry, char, result) {
  const key = keyOf(entry)
  tests[key] = { ...(tests[key] ?? {}), [char]: result }
  if (charsOf(entry).every((c) => tests[key][c])) finish(entry)
}

// The word is done: saved once per visit, or only ticked when signed out.
function finish (entry) {
  const key = keyOf(entry)
  if (status.value === 'signed-out') saved[key] = 'saved'
  else if (saved[key] === 'idle') save(entry)
}

/** The word's grade once every character is tested, else null. */
function gradeFor (entry) {
  const results = tests[keyOf(entry)]
  if (!results || !charsOf(entry).every((c) => results[c])) return null
  const total = combineResults(charsOf(entry).map((c) => results[c]))
  return { ...gradeOf(total), ...total }
}

function retest (entry) {
  const key = keyOf(entry)
  tests[key] = {}
  testRun[key] = (testRun[key] ?? 0) + 1
}

onMounted(() => { window.addEventListener('resize', onResize); load() })
onBeforeUnmount(() => window.removeEventListener('resize', onResize))
</script>

<template>
  <PageShell>
    <h1 class="write__title">{{ t('writeTitle') }}</h1>
    <ListPicker v-if="status === 'ready'" class="write__picker" :lists="pickerLists" :model-value="listId" @update:model-value="pickList" />

    <LoadingState v-if="status === 'loading'" :label="t('sentencesLoading')" />

    <template v-else-if="status === 'signed-out'">
      <p class="write__signin">
        <i18n-t keypath="writeDemoNote" tag="span" scope="global">
          <template #link><RouterLink :to="signInRoute(route.fullPath)">{{ t('demoSignInLink') }}</RouterLink></template>
        </i18n-t>
      </p>
      <ListPicker class="write__picker write__picker--guest" :lists="guestLists" :model-value="guest.listId.value" @update:model-value="(id) => { guest.listId.value = id }" />
      <LoadingState v-if="guest.status.value === 'loading'" :label="t('sentencesLoading')" />
      <div v-else-if="guest.status.value === 'error'" class="write__state" role="alert">
        <p>{{ t('sentencesError') }}</p>
        <AppButton variant="seal" @click="guest.load">{{ t('sentencesRetry') }}</AppButton>
      </div>
    </template>

    <div v-else-if="status === 'error'" class="write__state" role="alert">
      <p>{{ t('sentencesError') }}</p>
      <AppButton variant="seal" @click="load">{{ t('sentencesRetry') }}</AppButton>
    </div>

    <template v-if="status === 'ready' || (status === 'signed-out' && guest.status.value === 'ready')">
      <p v-if="!shownDays.length" class="write__state">{{ t('sentencesNoWords') }}</p>
      <section v-for="day in shownDays" :key="day.date" class="day" :aria-labelledby="day.date ? `day-${day.date}` : null">
        <!-- A box by each day, ticked once done, with no word beside it (Emily,
             2026-12-29). By the day, as a list sends one word a day. -->
        <div v-if="day.date" class="day__head">
          <h2 :id="`day-${day.date}`" class="day__title">{{ dayLabel(day.date) }}</h2>
          <p class="day__done" role="status"><TaskBox :done="dayDone(day)" /></p>
        </div>
        <article v-for="entry in day.words" :key="keyOf(entry)" class="word" :aria-labelledby="`word-${keyOf(entry)}`">
          <header class="word__head">
            <div>
              <p v-if="status === 'ready'" class="label">{{ listName(entry.list_id) }}</p>
              <!-- No characters here: the boxes show them (Emily, 2026-11-28),
                   and a Test must not. -->
              <component :is="day.date ? 'h3' : 'h2'" :id="`word-${keyOf(entry)}`" class="pinyin word__pinyin">{{ entry.word.pinyin }}</component>
              <p class="word__definition">{{ definitionOf(entry.word) }}</p>
            </div>
          </header>

          <!-- Practice and Test share one set of boxes: a switch above them, the
               square stays put, and Test drops the outline but keeps the dashed guides
               (Emily, 2026-12-11; it was two Learn/Test dropdowns). -->
          <!-- An earlier word starts with neither picked: Practice or Test opens it
               (Emily, 2026-12-29). -->
          <div class="word__modes" :class="{ 'word__modes--closed': !openFor(entry) }">
            <div class="mode__switch" role="group" :aria-label="t('writeModeLabel')" :aria-describedby="`word-${keyOf(entry)}`">
              <button
                v-for="m in ['learn', 'test']"
                :key="m"
                type="button"
                class="mode__option"
                :class="{ 'is-on': openFor(entry) === m }"
                :aria-pressed="openFor(entry) === m"
                :id="`toggle-${m}-${keyOf(entry)}`"
                @click="setMode(entry, m)"
              >{{ m === 'learn' ? t('writeLearn') : t('writeTest') }}</button>
            </div>
          </div>
          <template v-for="section in [openFor(entry)].filter(Boolean)" :key="section">
            <div :id="`${section}-${keyOf(entry)}`" class="mode__body">
              <p v-if="section === 'test'" class="mode__intro">{{ t('writeTestIntro') }}</p>
              <div class="word__chars">
                <template v-if="section === 'learn'">
                  <CharacterPractice
                    v-for="char in charsOf(entry)"
                    :key="char"
                    :char="char"
                    :size="boxSize"
                    @done="(result) => charDone(entry, char, result)"
                  />
                </template>
                <template v-else>
                  <CharacterPractice
                    v-for="char in charsOf(entry)"
                    :key="`${char}-${testRun[keyOf(entry)] ?? 0}`"
                    :char="char"
                    :size="boxSize"
                    mode="test"
                    @done="(result) => testDone(entry, char, result)"
                  />
                </template>
              </div>
              <!-- Done and the score sit under the boxes (Emily, 2026-11-30); no
                   grade word. Done belongs to Practice (2026-12-11), and shows here only
                   signed out, where there is no day heading for it. -->
              <div class="word__result">
                <p v-if="section === 'learn'" class="word__status" role="status">
                  <template v-if="!day.date && saved[keyOf(entry)] === 'saved'"><TaskBox done /> {{ t('writeWordDone') }}</template>
                  <template v-else-if="saved[keyOf(entry)] === 'saving'">{{ t('profileSaving') }}</template>
                  <template v-else-if="saved[keyOf(entry)] === 'failed'">
                    {{ t('writeSaveFailed') }}
                    <button type="button" class="word__retry" @click="save(entry)">{{ t('sentencesRetry') }}</button>
                  </template>
                </p>
                <p v-if="section === 'learn' && learnScoreFor(entry)" class="grade__detail" role="status">
                  {{ t('quizWriteScore', { percent: learnScoreFor(entry).percent, clean: learnScoreFor(entry).clean, strokes: learnScoreFor(entry).strokes }) }}
                </p>
                <p v-if="section === 'test' && praiseFor(entry)" class="grade__praise" lang="zh-CN" role="status">{{ praiseFor(entry) }}</p>
                <p v-if="section === 'test' && gradeFor(entry)" class="grade__detail" role="status">
                  <!-- Same words as the quiz's stroke questions (Emily, 2026-11-30). -->
                  {{ t('quizWriteScore', { percent: gradeFor(entry).percent, clean: gradeFor(entry).clean, strokes: gradeFor(entry).strokes }) }}
                </p>
              </div>
              <button v-if="section === 'test' && gradeFor(entry)" type="button" class="word__retry mode__again" @click="retest(entry)">{{ t('writeTestAgain') }}</button>
              <AppButton v-if="section === 'learn' && learnScoreFor(entry)" class="mode__next" variant="primary" shape="sm" @click="openTest(entry)">{{ t('writeNowTest') }}</AppButton>
            </div>
          </template>
        </article>
      </section>
    </template>
  </PageShell>
</template>

<style scoped>
.write__picker { margin: calc(-1 * var(--s-4)) 0 var(--s-8); }
.write__picker--guest { margin-top: 0; }
.write__signin { width: fit-content; margin: calc(-1 * var(--s-8)) 0 0; padding: var(--s-2) var(--s-4); font-size: var(--t-base); background-color: var(--c-panel); border-left: 4px solid var(--c-red-solid); }
.write__signin a { color: var(--c-red); font-weight: 600; }
.write__title { font-size: var(--t-2xl); line-height: var(--lh-tight); margin-bottom: var(--s-8); }
.write__state { display: flex; flex-direction: column; align-items: flex-start; gap: var(--s-4); }

/* Practice | Test: a two-part switch above the boxes (Emily, 2026-12-11). */
.mode__switch {
  display: inline-flex;
  border: var(--bw-rule) solid var(--c-ink);
}
.mode__option {
  min-width: 6.5rem;
  min-height: 2.75rem;
  padding: var(--s-2) var(--s-4);
  font: inherit;
  font-family: var(--f-label);
  font-weight: var(--w-semi);
  color: var(--c-ink);
  background-color: var(--c-panel);
  border: 0;
  cursor: pointer;
}
.mode__option + .mode__option { border-left: var(--bw-rule) solid var(--c-ink); }
.mode__option.is-on { color: var(--c-ground); background-color: var(--c-ink); }
.mode__option:focus-visible { outline: 3px solid var(--c-seal); outline-offset: 2px; }
.mode__body { padding-bottom: var(--s-6); border-top: var(--bw-hair) solid var(--c-rule); padding-top: var(--s-4); }
.mode__intro { margin: 0 0 var(--s-4); color: var(--c-body); }
.mode__again { margin-top: var(--s-4); }
.mode__next { margin-top: var(--s-4); }
/* Each word is a card, so it's clear where one word's Test ends and the next
   word begins (Emily, 2026-11-28). */
.word {
  padding: var(--s-6) var(--s-6) var(--s-2);
  background-color: var(--c-panel);
  border: var(--bw-heavy) solid var(--c-ink);
  box-shadow: var(--shadow-hard);
}
.word + .word { margin-top: var(--s-8); }
.day + .day { margin-top: var(--s-12); }
.day__head { display: flex; flex-wrap: wrap; align-items: center; gap: var(--s-2) var(--s-4); margin-bottom: var(--s-4); }
.day__title { margin: 0; font-size: var(--t-lg); }
.day__done { display: flex; margin: 0; }
.day__done :deep(svg) { width: 1.25rem; height: 1.25rem; }
.word__modes { margin-bottom: var(--s-4); }
.word__modes--closed { margin-bottom: 0; padding-bottom: var(--s-4); }
@media (max-width: 479px) { .word { padding: var(--s-4) var(--s-4) var(--s-1); } }
.word__result { display: flex; flex-wrap: wrap; align-items: center; gap: var(--s-2) var(--s-4); margin-top: var(--s-4); }
.word__result:has(.word__status:empty):not(:has(.grade__detail)) { display: none; }
.grade__praise { flex-basis: 100%; margin: 0; font-family: var(--f-hanzi); font-size: var(--t-lg); font-weight: var(--w-semi); line-height: var(--lh-tight); color: var(--c-red); }
.grade__detail { margin: 0; font-size: var(--t-sm); color: var(--c-muted); }
.word__head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: var(--s-4); margin-bottom: var(--s-4); }
.word__pinyin { margin: var(--s-2) 0 0; font-size: var(--t-xl); font-weight: var(--w-regular, 400); }
.word__definition { margin-top: var(--s-2); color: var(--c-body); }
.word__status { display: flex; align-items: center; gap: var(--s-2); margin: 0; color: var(--c-ink); }
.word__retry { padding: 0; font: inherit; color: var(--c-red); background: none; border: 0; text-decoration: underline; cursor: pointer; }
.word__chars { display: flex; flex-wrap: wrap; gap: var(--s-8); }
@media (max-width: 479px) { .word__chars { gap: var(--s-4); justify-content: space-between; } }
</style>

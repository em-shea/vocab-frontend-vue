<script setup>
import { useI18n } from 'vue-i18n'
import DoneCount from './DoneCount.vue'
import AppButton from '../AppButton.vue'
import TaskBox from '../TaskBox.vue'
import { usePreferencesStore } from '../../stores/preferences'
import { isTraditionalFor, wordCharacters } from '../../lib/listSets'

// Stroke order at a glance (Emily, 2026-11-23), laid out like the Quizzes and
// Sentences boxes: each of today's words with a Practise button or a tick.
// The past practice list was removed (Emily, 2026-11-29). Practice happens on /write.
// Shown only while WRITING_ENABLED is on (see ProfileView).
//
// Uses the same words as the word cards (wordProgress), so the count, the
// rows and the cards always agree.

const props = defineProps({
  progress: { type: Array, default: () => [] }, // lib/profile wordProgress
  count: { type: Object, default: () => ({ done: 0, total: 0 }) }, // { done, total } over today's words
  // Each word follows its list's character set (lib/listSets.js).
  subscriptions: { type: Array, default: () => [] }
})
const { t } = useI18n()
const prefs = usePreferencesStore()

const traditional = (entry) => isTraditionalFor(props.subscriptions, entry.list_id, prefs.isTraditional)
const characters = (entry) => wordCharacters(entry.word, traditional(entry))
</script>

<template>
  <section class="strokes" aria-labelledby="profile-strokes">
    <div class="strokes__box">
      <h2 class="activity-head activity-head--collect">
        <span id="profile-strokes">{{ t('profileWriting') }}</span><DoneCount :count="count" />
      </h2>
      <p v-if="!progress.length" class="strokes__empty">{{ t('profileSentencesNone') }}</p>

      <ul v-else class="strokes__list">
        <li v-for="{ entry, written } in progress" :key="entry.list_id">
          <span class="hanzi strokes__word" :lang="traditional(entry) ? 'zh-Hant' : 'zh-Hans'">{{ characters(entry) }}</span>
          <TaskBox v-if="written" done />
          <AppButton v-else as="RouterLink" variant="primary" shape="sm" :to="{ name: 'write', query: { list_id: entry.list_id } }"
            :aria-label="t('profileWritingStartFor', { word: characters(entry) })">
            {{ t('profileWritingStart') }}
          </AppButton>
        </li>
      </ul>

    </div>
  </section>
</template>

<style scoped>
.strokes { display: flex; flex-direction: column; gap: var(--s-4); }
.strokes__box {
  display: flex;
  flex-direction: column;
  gap: var(--s-4);
  padding: var(--s-6);
  background-color: var(--c-panel);
  border: var(--bw-rule) solid var(--c-ink);
}
.strokes__empty { color: var(--c-body); }
.strokes__list { display: flex; flex-direction: column; margin: 0; padding: 0; list-style: none; }
.strokes__list > li { display: flex; align-items: center; justify-content: space-between; gap: var(--s-4); min-height: 3rem; padding: var(--s-2) 0; }
.strokes__list > li + li { border-top: var(--bw-hair) solid var(--c-rule); }
.strokes__word { font-size: var(--t-lead); color: var(--c-ink); }
</style>

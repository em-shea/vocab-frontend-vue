<script setup>
import { useI18n } from 'vue-i18n'
import AppButton from '../AppButton.vue'
import { scorePercent } from '../../lib/profile'
import DoneCount from './DoneCount.vue'
import TaskBox from '../TaskBox.vue'

// One slot per subscribed list for today's word: a button to take that list's
// quiz, or a tick and the score once done. The past week's quizzes list was
// removed (Emily, 2026-11-29); GET /quizzes still decides the ticks.

const props = defineProps({
  count: { type: Object, required: true },      // { done, total } over today's words
  status: { type: String, default: 'loading' }, // loading | ready | error
  progress: { type: Array, default: () => [] }, // lib/profile wordProgress, one per list
  listName: { type: Function, required: true }
})
const emit = defineEmits(['retry'])
const { t } = useI18n()

const score = (quiz) => t('profileHistoryScoreValue', {
  correct: quiz.correct_answers,
  total: quiz.question_quantity,
  percent: scorePercent(quiz)
})
</script>

<template>
  <section class="quizzes" aria-labelledby="profile-quizzes">
    <div class="quizzes__box">
      <h2 class="activity-head activity-head--quest">
        <span id="profile-quizzes">{{ t('profileQuizzesTitle') }}</span><DoneCount :count="count" />
      </h2>
      <ul v-if="progress.length" class="slots">
        <li v-for="{ entry, quiz } in progress" :key="entry.list_id" class="slot">
          <span class="slot__list">{{ listName(entry.list_id) }}</span>
          <span v-if="quiz" class="slot__done">
            <span class="slot__score">{{ score(quiz) }}</span>
            <TaskBox done />
          </span>
          <AppButton v-else as="RouterLink" variant="primary" shape="sm"
            :to="{ name: 'quiz', query: { list_id: entry.list_id, date_range: '14', ques: '10' } }"
            :aria-label="t('profileQuizTakeFor', { list: listName(entry.list_id) })">
            {{ t('profileQuizTakeShort') }}
          </AppButton>
        </li>
      </ul>

      <p v-if="status === 'loading'" class="quizzes__state" role="status">{{ t('profileLoading') }}</p>

      <div v-else-if="status === 'error'" class="quizzes__state" role="alert">
        <p>{{ t('profileHistoryError') }}</p>
        <AppButton variant="quiet" shape="sm" @click="emit('retry')">{{ t('profileRetry') }}</AppButton>
      </div>
    </div>
  </section>
</template>

<style scoped>
.quizzes { display: flex; flex-direction: column; gap: var(--s-4); }

.slots { display: flex; flex-direction: column; margin: 0; padding: 0; list-style: none; }
.slot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--s-4);
  min-height: 3rem;
  padding: var(--s-2) 0;
}
.slot + .slot { border-top: var(--bw-hair) solid var(--c-rule); }
.slot__list { color: var(--c-ink); font-weight: 600; }
.slot__done { display: flex; align-items: center; gap: var(--s-3); color: var(--c-ink); }
.slot__score { font-size: var(--t-base); }

.quizzes__state {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--s-3);
  color: var(--c-body);
}

.quizzes__box {
  display: flex;
  flex-direction: column;
  gap: var(--s-4);
  padding: var(--s-6);
  background-color: var(--c-panel);
  border: var(--bw-rule) solid var(--c-ink);
}


</style>

<script setup>
import { computed, ref, watchEffect } from 'vue'
import { useI18n } from 'vue-i18n'

import TaskBox from '../TaskBox.vue'
import BadgeSeal from '../BadgeSeal.vue'
import AppButton from '../AppButton.vue'
import { knownBadges } from '../../lib/badges'
import DoneCount from './DoneCount.vue'
import { allDone, hiddenHere, hideHere, seenHere, markSeen } from '../../lib/firstSteps'

// The getting-started checklist under the name card (rules in lib/firstSteps.js).
// Steps still to do have an arrow button to their page; done ones are ticked. Hidden for good
// once all are done, or on this device with "Hide".
const props = defineProps({
  steps: { type: Array, required: true },
  badges: { type: Array, default: () => [] }, // earned, from GET /progress
  handle: { type: String, default: null } // public profile handle, for the link
})
// Each done step shows its badge; the well-done message shows them all in a line.
const earned = computed(() => knownBadges(props.badges))
const hasBadge = (step) => step.done && step.badge && earned.value.includes(step.badge)
const { t } = useI18n()

const hidden = ref(hiddenHere())
const seen = ref(seenHere())
const done = computed(() => props.steps.length > 0 && allDone(props.steps))
// The list while there is something to do; once all is done, the well-done
// message, but only for someone who saw the list unfinished on this device.
const mode = computed(() => {
  if (hidden.value || !props.steps.length) return 'none'
  if (!done.value) return 'list'
  return seen.value ? 'done' : 'none'
})
watchEffect(() => {
  if (mode.value === 'list' && !seen.value) { markSeen(); seen.value = true }
})
const count = computed(() => ({ done: props.steps.filter((s) => s.done).length, total: props.steps.length }))

function hide () {
  hideHere()
  hidden.value = true
}
</script>

<template>
  <section v-if="mode === 'done'" class="steps steps--done" aria-labelledby="steps-title">
    <div class="steps__top">
      <h2 id="steps-title" class="steps__title">{{ t('firstStepsDoneTitle') }}</h2>
      <button type="button" class="steps__hide" @click="hide">{{ t('firstStepsHide') }}</button>
    </div>
    <div v-if="earned.length" class="steps__badges">
      <BadgeSeal v-for="id in earned" :id="id" :key="id" />
    </div>
    <p class="steps__text">{{ t('firstStepsDoneBody') }}</p>
    <!-- Links to their public profile and their row on the leaderboard (Emily, 2026-11-30). -->
    <div class="steps__links">
      <AppButton v-if="handle" as="RouterLink" variant="primary" shape="sm" :to="{ name: 'public-profile', params: { handle } }">{{ t('firstStepsDoneProfile') }}</AppButton>
      <AppButton as="RouterLink" variant="primary" shape="sm" :to="{ name: 'leaderboard', hash: '#you' }">{{ t('firstStepsDoneLink') }}</AppButton>
    </div>
  </section>
  <section v-else-if="mode === 'list'" class="steps" aria-labelledby="steps-title">
    <div class="steps__top">
      <h2 id="steps-title" class="steps__title">{{ t('firstStepsTitle') }}<DoneCount :count="count" /></h2>
      <button type="button" class="steps__hide" @click="hide">{{ t('firstStepsHide') }}</button>
    </div>
    <ol class="steps__list">
      <li v-for="step in steps" :key="step.id" class="steps__item" :class="{ 'steps__item--done': step.done }">
        <TaskBox :done="step.done" />
        <span class="steps__text">{{ t(`firstSteps_${step.id}`) }}</span>
        <BadgeSeal v-if="hasBadge(step)" :id="step.badge" small />
        <!-- An arrow button for each step still to do (Emily, 2026-11-30). -->
        <RouterLink v-if="!step.done" class="steps__go" :to="step.to" :aria-label="t(`firstSteps_${step.id}`)">
          <svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="square" aria-hidden="true" focusable="false"><path d="M3 8h9M8.5 4l4 4-4 4" /></svg>
        </RouterLink>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.steps {
  display: flex;
  flex-direction: column;
  gap: var(--s-4);
  padding: var(--s-6);
  background-color: var(--c-panel);
  border: var(--bw-rule) solid var(--c-ink);
}
.steps__top { display: flex; align-items: baseline; justify-content: space-between; gap: var(--s-4); }
.steps__title { margin: 0; font-size: var(--t-lg); }
.steps__hide {
  padding: var(--s-2);
  font: inherit;
  font-size: var(--t-base);
  color: var(--c-muted);
  background: none;
  border: 0;
  text-decoration: underline;
  text-underline-offset: 0.2em;
  cursor: pointer;
}
.steps__list { display: flex; flex-direction: column; gap: var(--s-3); margin: 0; padding: 0; list-style: none; }
.steps__item { display: flex; align-items: center; gap: var(--s-3); font-size: var(--t-body-lg); }
.steps__text { flex: 1; min-width: 0; }
.steps__go {
  display: inline-flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: 2.5rem;
  height: 2.5rem;
  color: var(--c-on-button);
  background-color: var(--c-button);
  border: var(--bw-rule) solid var(--c-ink);
  box-shadow: var(--shadow-hard);
}
.steps__go:active { transform: translate(2px, 2px); box-shadow: none; }
/* One line of badges, even on a phone. */
.steps--done .steps__text { margin: 0; font-size: var(--t-body-lg); }
/* Two equal buttons side by side, phone included. */
.steps__links { display: grid; grid-template-columns: repeat(2, minmax(0, max-content)); gap: var(--s-4); }
.steps__links > * { justify-content: center; }
.steps__badges { display: flex; flex-wrap: wrap; gap: var(--s-2); }
.steps__badges :deep(.badge) { width: 4.25rem; }
/* Keep the hover explanations of badges at the card's edges on screen: the
   first opens rightward, the last and the checklist's (right-hand) badges leftward. */
.steps__badges :deep(.badge:first-child .badge__why) { left: 0; transform: none; }
.steps__badges :deep(.badge:last-child .badge__why),
.steps__item :deep(.badge__why) { left: auto; right: 0; transform: none; }
.steps__item--done .steps__text { color: var(--c-muted); text-decoration: line-through; }
</style>

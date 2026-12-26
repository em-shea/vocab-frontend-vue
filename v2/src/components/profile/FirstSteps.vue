<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'

import TaskBox from '../TaskBox.vue'
import SectionHead from '../SectionHead.vue'
import BadgeSeal from '../BadgeSeal.vue'
import AppButton from '../AppButton.vue'
import { allBadges } from '../../lib/badges'
import stepsPrint from '../../assets/prints/hero-story.jpg'
import { useHeroesStore } from '../../stores/heroes'
import { hideHere, modeHere } from '../../lib/firstSteps'

// The getting-started checklist under the name card (rules in lib/firstSteps.js).
// Steps still to do have an arrow button to their page; done ones are ticked. Hidden for good
// once all are done, or on this device with "Hide".
const props = defineProps({
  steps: { type: Array, required: true },
  badges: { type: Array, default: () => [] } // earned, from GET /progress
})
// Each done step shows its badge; the well-done message shows them all in a line.
const earned = computed(() => allBadges(props.badges))
const hasBadge = (step) => step.done && step.badge && earned.value.includes(step.badge)
const { t } = useI18n()
// Finishing the list brings the first hero (Emily, 2026-12-26).
const heroes = useHeroesStore()
const bringsHero = computed(() => heroes.enabled && Boolean(heroes.body?.next?.first))

const hidden = ref(false)
// The list while there is something to do; once all is done, the well-done
// message (only for someone who saw the list unfinished here). Each hides
// itself a few days after it first appeared (rules in lib/firstSteps.js).
const mode = computed(() => (hidden.value ? 'none' : modeHere({ steps: props.steps })))

function hide () {
  hideHere()
  hidden.value = true
}
</script>

<template>
  <!-- Heading and Hide sit above the red box, like Today's word beside it
       (Emily, 2026-11-30). -->
  <section v-if="mode !== 'none'" class="getting" aria-labelledby="steps-title">
    <div class="getting__top">
      <SectionHead class="getting__head">
        <span id="steps-title">{{ mode === 'done' ? t('firstStepsDoneTitle') : t('firstStepsTitle') }}</span>
      </SectionHead>
      <button type="button" class="getting__hide" @click="hide">{{ t('firstStepsHide') }}</button>
    </div>
    <div v-if="mode === 'done'" class="steps steps--done">
      <img class="steps__print" :src="stepsPrint" alt="" aria-hidden="true">
      <div v-if="earned.length" class="steps__badges">
        <BadgeSeal v-for="id in earned" :id="id" :key="id" />
      </div>
      <p class="steps__text">{{ heroes.unopened ? t('firstStepsDoneHero') : t('firstStepsDoneBody') }}</p>
      <!-- Links to their row on the leaderboard (Emily, 2026-11-30). -->
      <div class="steps__links">
        <AppButton v-if="heroes.unopened" as="RouterLink" variant="primary" shape="sm" :to="{ name: 'inbox' }">{{ t('heroOpenInbox') }}</AppButton>
        <AppButton as="RouterLink" variant="primary" shape="sm" :to="{ name: 'leaderboard', hash: '#you' }">{{ t('firstStepsDoneLink') }}</AppButton>
      </div>
    </div>
    <div v-else class="steps">
      <img class="steps__print" :src="stepsPrint" alt="" aria-hidden="true">
      <!-- Tells people the steps earn badges (Emily, 2026-12-01). -->
      <p class="steps__intro">{{ bringsHero ? t('firstStepsIntroHero') : t('firstStepsIntro') }}</p>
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
    </div>
  </section>
</template>

<style scoped>
/* Seal red with a faint woodblock print behind, to stand out (Emily, 2026-11-30).
   Colours inside are remapped so text, boxes and badges read on the red. */
.steps {
  --c-ink: #FFFFFF;
  --c-body: #FFFFFF;
  --c-muted: rgb(255 255 255 / 0.82);
  --c-panel: transparent;
  --c-fill: #FFFFFF;
  --c-on-fill: #C93F1F;
  position: relative;
  isolation: isolate;
  display: flex;
  flex-direction: column;
  gap: var(--s-4);
  padding: var(--s-6);
  color: #FFFFFF;
  background-color: #C93F1F;
  border: var(--bw-rule) solid #1B2140;
  box-shadow: 6px 6px 0 #1B2140;
}
.steps__print {
  position: absolute;
  inset: 0;
  z-index: -1;
  width: 100%;
  height: 100%;
  object-fit: cover;
  filter: grayscale(1) contrast(1.2);
  mix-blend-mode: multiply;
  opacity: 0.22;
}
.getting { display: flex; flex-direction: column; gap: var(--s-4); }
.getting__top { display: flex; align-items: baseline; justify-content: space-between; gap: var(--s-4); }
.getting__head { flex: 1; min-width: 0; }
.getting__hide {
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
.steps__intro { margin: 0; font-size: var(--t-body-lg); }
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

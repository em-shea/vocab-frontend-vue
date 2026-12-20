<script setup>
import { ref, computed, nextTick, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppButton from '../AppButton.vue'
import WordCard from '../WordCard.vue'
import ExampleSentences from '../ExampleSentences.vue'
import { fieldText } from '../../lib/quiz'
import CharacterPractice from '../write/CharacterPractice.vue'
import { charactersOf, combineResults, gradeOf } from '../../lib/writing'
import { useDefinition } from '../../lib/cnDefinitions'
import { usePreferencesStore } from '../../stores/preferences'

// One question: a prompt, four options, then the marks and the way on.
//
// Colour is never the only signal. The chosen and correct options also carry
// a mark and words for screen readers, and the result is announced.

const props = defineProps({
  question: { type: Object, required: true }, // { answer, options, type } from lib/quiz
  last: { type: Boolean, default: false }
})
const emit = defineEmits(['answer', 'next'])
const { t } = useI18n()
const prefs = usePreferencesStore()

const chosen = ref(null)
const showWords = ref(false)
const prompt = ref(null)
const nextButton = ref(null)

// Definitions follow 中文 mode, like the word cards. Which options are offered
// is still decided on the English (lib/quiz), so this only changes the text.
const definitionOf = useDefinition()
const text = (entry, field) => field === 'definition' ? definitionOf(entry?.word) : fieldText(entry, field, prefs.characterSet)
const promptText = computed(() => text(props.question.answer, props.question.type.question))

const CHOOSE = { definition: 'quizChooseDefinition', pinyin: 'quizChoosePinyin', characters: 'quizChooseCharacters' }
const instruction = computed(() => t(CHOOSE[props.question.type.answers]))

// Characters in the study face, pinyin in its colour, definitions as text.
const styleFor = (field) => ({ characters: 'hanzi', pinyin: 'pinyin', definition: 'is-definition' })[field]

const answered = computed(() => chosen.value !== null)

// Writing questions (lib/quiz WRITING): blank boxes, one per character; right
// when the strokes score 80% or more (lib/writing gradeOf). "Show answer"
// gives up and counts as wrong. After a wrong answer the characters are shown
// with outlined practice boxes, which the learner fills in themselves to fix
// their mistakes, for no points (Emily, 2026-11-28).
const writing = computed(() => props.question.type.answers === 'writing')
const writeChars = computed(() => charactersOf(props.question.answer.word, prefs.isTraditional))
const writeResults = ref({})
const writeGrade = ref(null)
const run = ref(0)
const boxSize = computed(() => {
  const w = typeof window === 'undefined' ? 1024 : window.innerWidth
  const n = Math.max(1, writeChars.value.length)
  return Math.min(160, Math.floor((Math.min(w, 640) - 48 - (n - 1) * 12) / n))
})

function charWritten (char, result) {
  if (answered.value) return
  writeResults.value = { ...writeResults.value, [char]: result }
  if (!writeChars.value.every((c) => writeResults.value[c])) return
  const total = combineResults(writeChars.value.map((c) => writeResults.value[c]))
  writeGrade.value = { ...gradeOf(total), ...total }
  finish(writeGrade.value.passed)
}

const gaveUp = ref(false)

function giveUp () {
  if (answered.value) return
  writeGrade.value = null
  gaveUp.value = true
  finish(false)
}

function finish (passed) {
  chosen.value = props.question.answer
  writtenRight.value = passed
  emit('answer', { chosen: props.question.answer, correct: passed })
  nextTick(() => nextButton.value?.$el?.focus())
}

const writtenRight = ref(false)
const correct = computed(() => writing.value ? writtenRight.value : chosen.value === props.question.answer)

function choose (entry) {
  if (answered.value) return
  chosen.value = entry
  emit('answer', { chosen: entry, correct: entry === props.question.answer })
  // Keyboard users land on the way forward rather than back at the top.
  nextTick(() => nextButton.value?.$el?.focus())
}

function state (entry) {
  if (!answered.value) return ''
  if (entry === props.question.answer) return 'right'
  if (entry === chosen.value) return 'wrong'
  return 'other'
}

// A new question resets the card and moves focus to its prompt.
watch(() => props.question, () => {
  chosen.value = null
  showWords.value = false
  writeResults.value = {}
  writeGrade.value = null
  gaveUp.value = false
  writtenRight.value = false
  run.value++
  nextTick(() => prompt.value?.focus())
})

defineExpose({ focusPrompt: () => prompt.value?.focus() })
</script>

<template>
  <section class="question">
    <h2 v-if="!writing" ref="prompt" class="question__prompt" :class="styleFor(question.type.question)" tabindex="-1">
      {{ promptText }}
    </h2>
    <template v-if="writing">
      <!-- The word card's order: characters, pinyin, meaning (Emily,
           2026-11-28). The characters' line is held blank until the answer,
           so nothing below moves when they appear. -->
      <div class="question__reading">
        <p class="hanzi question__revealed" :class="{ 'is-hidden': !answered }" :aria-hidden="!answered"
          :lang="prefs.isTraditional ? 'zh-Hant' : 'zh-Hans'">{{ writeChars.join('') }}</p>
        <p class="pinyin question__pinyin">{{ question.answer.word.pinyin }}</p>
        <h2 ref="prompt" class="question__prompt question__meaning is-definition" tabindex="-1">{{ promptText }}</h2>
      </div>
      <p class="sr-only">{{ t('quizWriteChars') }}</p>
      <!-- The blank boxes stay after Show answer, so the learner can keep
           writing with no outline to lean on. -->
      <div class="question__write">
        <CharacterPractice
          v-for="char in writeChars"
          :key="`${char}-${run}`"
          :char="char"
          :size="boxSize"
          mode="test"
          @done="(result) => charWritten(char, result)"
        />
      </div>
      <p v-if="answered && writeGrade" class="question__grade">
        {{ t('quizWriteScore', { percent: writeGrade.percent, clean: writeGrade.clean, strokes: writeGrade.strokes }) }}
      </p>
      <button v-if="!answered" type="button" class="question__toggle question__giveup" @click="giveUp">{{ t('quizShowAnswer') }}</button>
      <!-- Wrong or given up: the answer, then outlined boxes to practice it. -->
      <div v-if="answered && !correct" class="question__practice">
        <p class="question__instruction">{{ t('quizWritePractice') }}</p>
        <div class="question__write">
          <CharacterPractice
            v-for="char in writeChars"
            :key="`practice-${char}-${run}`"
            :char="char"
            :size="boxSize"
          />
        </div>
      </div>
    </template>

    <p v-if="!writing" class="sr-only">{{ instruction }}</p>

    <ul v-if="!writing" class="question__options">
      <li v-for="entry in question.options" :key="entry.word.word_id ?? entry.word.simplified">
        <button
          type="button"
          class="option"
          :class="[styleFor(question.type.answers), state(entry) && `option--${state(entry)}`]"
          :disabled="answered"
          :aria-pressed="entry === chosen"
          @click="choose(entry)"
        >
          <span class="option__text">{{ text(entry, question.type.answers) }}</span>
          <span v-if="state(entry) === 'right'" class="option__mark" aria-hidden="true">✓</span>
          <span v-else-if="state(entry) === 'wrong'" class="option__mark" aria-hidden="true">✗</span>
        </button>
      </li>
    </ul>

    <p class="sr-only" role="status">
      <template v-if="answered">
        {{ correct ? t('quizCorrect') : t('quizWrong', { answer: writing ? writeChars.join('') : text(question.answer, question.type.answers) }) }}
      </template>
    </p>

    <div v-if="answered" class="question__after">
      <AppButton ref="nextButton" variant="primary" @click="emit('next')">
        {{ last ? t('quizFinish') : t('quizNext') }}
      </AppButton>
      <button type="button" class="question__toggle" :aria-expanded="showWords" @click="showWords = !showWords">
        {{ showWords ? t('quizHideWords') : t('quizShowWords') }}
      </button>
    </div>

    <ul v-if="answered && showWords" class="question__words">
      <li v-for="entry in (writing ? [question.answer] : question.options)" :key="entry.word.word_id ?? entry.word.simplified">
        <!-- Example sentences under each word, as on the profile cards (Emily, 2026-12-20). -->
        <WordCard :word="entry.word" compact>
          <ExampleSentences :word="entry.word" />
        </WordCard>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.question { display: flex; flex-direction: column; gap: var(--s-4); }

.question__prompt {
  margin: var(--s-4) 0 0;
  font-size: var(--t-3xl);
  line-height: var(--lh-tight);
  color: var(--c-ink);
  outline: none;
  overflow-wrap: anywhere;
}
.question__prompt.pinyin { font-size: var(--t-2xl); }
.question__prompt.is-definition { font-family: var(--f-ui); font-size: var(--t-lg); font-weight: var(--w-semi); line-height: var(--lh-snug); }


.question__options {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--s-3);
  /* More room between the question and its answers (Emily, 2026-11-28). */
  margin: var(--s-6) 0 0;
  padding: 0;
  list-style: none;
}

.option {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--s-3);
  width: 100%;
  min-height: 3.5rem;
  padding: var(--s-3) var(--s-4);
  font-family: var(--f-ui);
  text-align: left;
  color: var(--c-ink);
  background-color: var(--c-raised);
  border: var(--bw-heavy) solid var(--c-ink);
  box-shadow: var(--shadow-hard);
  cursor: pointer;
  transition: transform 90ms ease-out, box-shadow 90ms ease-out;
}
.option:hover:not(:disabled) { background-color: var(--c-panel); }
.option:active:not(:disabled) { transform: translate(3px, 3px); box-shadow: none; }
.option:focus-visible { outline: 2px solid var(--c-red); outline-offset: 3px; }
.option:disabled { cursor: default; }

.option.hanzi { font-family: var(--f-hanzi); }
.option.pinyin { font-family: var(--f-label); }
.option.hanzi .option__text { font-size: var(--t-lg); }
.option.pinyin .option__text { font-size: var(--t-lead); }
.option.is-definition .option__text {
  font-size: var(--t-body);
  /* Some definitions run to a dozen senses; three lines is enough to choose. */
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.option--right { background-color: var(--c-button); color: var(--c-on-button); }
.option--right .option__text { color: var(--c-on-button); }
.option--wrong { background-color: var(--c-red-solid); color: var(--c-on-red); border-color: var(--c-red-solid); }
.option--wrong .option__text { color: var(--c-on-red); }
.option--other { opacity: 0.55; box-shadow: none; }

.option__mark { font-size: var(--t-lg); font-weight: var(--w-bold); flex: none; }

/* Instruction and result use the global .sr-only: read out but not shown,
   since the options and the ✓/✗ marks say the same thing on screen. */

/* Next question centred and wide, so a thumb finds it quickly; Show answers
   sits below it (Emily, 2026-11-27). */
.question__after { display: flex; flex-direction: column; align-items: center; gap: var(--s-4); }
.question__after > :first-child { width: 100%; max-width: 20rem; justify-content: center; }

.question__toggle {
  padding: 0;
  font: inherit;
  font-size: var(--t-base);
  color: var(--c-ink);
  background: none;
  border: 0;
  text-decoration: underline;
  text-underline-offset: 3px;
  cursor: pointer;
}

.question__words {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 14rem), 1fr));
  gap: var(--s-4);
  margin: 0;
  padding: 0;
  list-style: none;
}
.question__words > li { display: flex; }
.question__words > li > * { flex: 1; }

@media (min-width: 720px) {
  .question__options { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.question__reading { display: flex; flex-direction: column; gap: var(--s-1); }
.question__revealed { margin: var(--s-4) 0 0; font-size: var(--t-3xl); line-height: var(--lh-tight); color: var(--c-ink); }
.question__revealed.is-hidden { visibility: hidden; }
.question__meaning { margin: var(--s-2) 0 0; }
.question__pinyin { margin: 0; font-size: var(--t-xl); color: var(--c-ink); }
.question__instruction { margin: 0; color: var(--c-body); }
.question__write { display: flex; flex-wrap: wrap; gap: 12px; margin-top: var(--s-2); }
.question__grade { margin: 0; font-weight: var(--w-semi); color: var(--c-ink); }
.question__answer { margin: 0; font-size: var(--t-3xl); line-height: var(--lh-tight); color: var(--c-ink); }
.question__practice { display: flex; flex-direction: column; gap: var(--s-3); padding-top: var(--s-4); border-top: var(--bw-hair) solid var(--c-rule); }
.question__giveup { align-self: flex-start; }
</style>

// Handwriting practice rules. The page (views/WriteView.vue) practises each
// character of today's words with Hanzi Writer; these helpers are the parts
// that don't need a browser.

const HAN = /\p{Script=Han}/u

/** The characters to practise for a word, in its set, Han only, repeats kept once. */
export function charactersOf (word = {}, traditional = false) {
  const text = (traditional ? (word.traditional || word.simplified) : word.simplified) ?? ''
  return [...new Set([...String(text)].filter((c) => HAN.test(c)))]
}

/** What POST /writing stores once every character of a word is done. */
export function writingPayload (entry, characterSet) {
  return {
    list_id: entry.list_id,
    word_id: entry.word?.word_id ?? '',
    characters: entry.word?.simplified ?? '',
    character_set: characterSet,
    date: entry.date_sent
  }
}

// Stroke data: Make Me a Hanzi via hanzi-writer-data (Arphic Public License),
// fetched per character from jsDelivr, pinned to one version. The service
// worker keeps what has been fetched (vite.config.js).
export const STROKE_DATA_VERSION = '2.0.1'
export const strokeDataUrl = (char) =>
  `https://cdn.jsdelivr.net/npm/hanzi-writer-data@${STROKE_DATA_VERSION}/${encodeURIComponent(char)}.json`

// ── Writing tests (Emily, 2026-11-28) ──────────────────────────────────────
// A test is the same box with no outline: the learner writes from memory and
// can ask for a hint (the next stroke flashes). Three misses on one stroke
// flash it too, and count as a hint.
//
// Grading: a stroke scores when it is written right first time without a
// hint. score = scoring strokes ÷ all strokes, across a word's characters.
//   Perfect   100%, no hints
//   Great     80% or more
//   Good      50% or more
//   Keep practicing  below 50%
// In a quiz, a writing question is right at 80% or more ("Great" or better).

export const AUTO_HINT_AFTER = 3
// Hanzi Writer's stroke matching: 1 is its default. 1.5 scales its distance
// and length limits by half again, so a right-shaped stroke can start or end
// up to about 37% of the box from where it should (default about 25%). In
// crowded characters a stroke far enough off to look like a later one is
// still refused, and slightly more often than at 1 (Hanzi Writer then tightens
// the check), so this is a trade-off, tested in write.spec.js.
export const LENIENCY = 1.5
export const PASS_PERCENT = 80

/** Adds up per-character results { strokes, clean, hints, mistakes }. */
export function combineResults (results = []) {
  return results.reduce((sum, r) => ({
    strokes: sum.strokes + (r?.strokes ?? 0),
    clean: sum.clean + (r?.clean ?? 0),
    hints: sum.hints + (r?.hints ?? 0),
    mistakes: sum.mistakes + (r?.mistakes ?? 0)
  }), { strokes: 0, clean: 0, hints: 0, mistakes: 0 })
}

/** { percent, grade, passed } for a combined result. */
export function gradeOf ({ strokes = 0, clean = 0, hints = 0 } = {}) {
  const percent = strokes ? Math.round((clean / strokes) * 100) : 0
  const grade = percent === 100 && !hints ? 'perfect'
    : percent >= PASS_PERCENT ? 'great'
      : percent >= 50 ? 'good'
        : 'practice'
  return { percent, grade, passed: percent >= PASS_PERCENT }
}

// Saved on this device: whether the test section has been unlocked (it opens
// by default once the learner has finished their first Learn word) and
// whether quizzes include writing questions (on unless turned off).
const UNLOCK_KEY = 'hhtt.writeTestUnlocked'
const QUIZ_KEY = 'hhtt.quizWriting'
const read = (key) => { try { return window.localStorage.getItem(key) } catch { return null } }
const write = (key, value) => { try { window.localStorage.setItem(key, value) } catch { /* private mode */ } }

export const testUnlocked = () => read(UNLOCK_KEY) === '1'
export const unlockTest = () => write(UNLOCK_KEY, '1')
export const quizWritingOn = () => read(QUIZ_KEY) !== 'off'
export const setQuizWriting = (on) => write(QUIZ_KEY, on ? 'on' : 'off')

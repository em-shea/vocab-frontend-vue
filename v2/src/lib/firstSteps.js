// First steps on the profile (Emily, 2026-11-30): a short checklist that walks
// a new learner through setting up their profile and trying each kind of
// practice. Every step earns a badge (joining the leaderboard included,
// Emily 2026-12-01); each step ticks off with its badge (GET /progress
// `badges`, the same rules as public profiles), so it counts all-time activity.
// Until the backend returns badges, the last ten days of activity stand in.
// Once every step is done, a well-done message with a link to the learner's
// place on the leaderboard, until hidden (Emily, 2026-11-30).
// The unfinished list stays LIST_DAYS (two weeks) after it first appeared on
// this device; the well-done message DONE_DAYS (Emily, 2026-11-30).

const HIDDEN_KEY = 'hhtt.firstStepsHidden'
// Set once the unfinished checklist has been shown here, so finishing it brings
// a well-done message, but someone who had already done everything never sees it.
// Both hold the time (ms) each was first shown; an older '1' counts from now.
const SEEN_KEY = 'hhtt.firstStepsSeen'
const DONE_SEEN_KEY = 'hhtt.firstStepsDoneSeen'
export const LIST_DAYS = 14
export const DONE_DAYS = 3
const DAY_MS = 24 * 60 * 60 * 1000

function recent (activity, test) {
  return Object.values(activity ?? {}).some((day) => (day?.review_words ?? []).some(test))
}

/**
 * The steps, in order: [{ id, done, to, badge? }]. A practice step names the
 * badge it earns, shown beside it once done. Sentences and stroke order only
 * while those features are switched on.
 */
export function firstSteps ({ user, badges, quizzes = [], sentencesOn = true, writingOn = true } = {}) {
  const activity = user?.activity
  const has = (id, fallback) => (Array.isArray(badges) ? badges.includes(id) : fallback)
  const named = Boolean(user?.user_alias && user.user_alias !== 'Not set')
  const steps = [
    { id: 'profile', done: named && Boolean(user?.public_profile), to: { name: 'profile-settings' }, badge: 'joined_leaderboard' },
    {
      id: 'quiz',
      done: has('first_quiz', quizzes.length > 0 || Object.values(activity ?? {}).some((d) => d?.quiz)),
      to: { name: 'quiz' },
      badge: 'first_quiz'
    }
  ]
  if (sentencesOn) {
    steps.push({ id: 'sentence', done: has('first_sentence', recent(activity, (w) => w?.sentence?.sentence)), to: { name: 'sentences' }, badge: 'first_sentence' })
  }
  if (writingOn) {
    steps.push({ id: 'write', done: has('first_stroke_order', recent(activity, (w) => w?.written === true)), to: { name: 'write' }, badge: 'first_stroke_order' })
  }
  return steps
}

export const allDone = (steps) => steps.every((s) => s.done)

export function hiddenHere () {
  try { return localStorage.getItem(HIDDEN_KEY) === '1' } catch { return false }
}

function readTime (key) {
  try {
    const v = localStorage.getItem(key)
    if (v == null) return null
    const n = Number(v)
    if (Number.isFinite(n) && n > 1) return n
    // An older '1' (before times were kept): count from now.
    const now = Date.now()
    localStorage.setItem(key, String(now))
    return now
  } catch { return null }
}

function writeTime (key, now) {
  try { localStorage.setItem(key, String(now)) } catch { /* private mode: shows again next time */ }
}

const expired = (since, now, days) => since != null && now - since >= days * DAY_MS

/**
 * What to show on this device: 'list', 'done' or 'none'. Records when the
 * list, and then the well-done message, were first shown.
 */
export function modeHere ({ steps, now = Date.now() }) {
  if (hiddenHere() || !steps.length) return 'none'
  const seenAt = readTime(SEEN_KEY)
  if (!allDone(steps)) {
    if (expired(seenAt, now, LIST_DAYS)) return 'none'
    if (seenAt == null) writeTime(SEEN_KEY, now)
    return 'list'
  }
  // Done: only for someone who saw the list unfinished here.
  if (seenAt == null) return 'none'
  const doneAt = readTime(DONE_SEEN_KEY)
  if (expired(doneAt, now, DONE_DAYS)) return 'none'
  if (doneAt == null) writeTime(DONE_SEEN_KEY, now)
  return 'done'
}

export function hideHere () {
  try { localStorage.setItem(HIDDEN_KEY, '1') } catch { /* private mode: shows again next time */ }
}

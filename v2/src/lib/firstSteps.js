// First steps on the profile (Emily, 2026-11-30): a short checklist that walks
// a new learner through setting up their profile and trying each kind of
// practice. Each practice step ticks off with its badge (GET /progress
// `badges`, the same rules as public profiles), so it counts all-time activity.
// Until the backend returns badges, the last ten days of activity stand in.
// Once every step is done, a well-done message with a link to the learner's
// place on the leaderboard, until hidden (Emily, 2026-11-30).

const HIDDEN_KEY = 'hhtt.firstStepsHidden'
// Set once the unfinished checklist has been shown here, so finishing it brings
// a well-done message, but someone who had already done everything never sees it.
const SEEN_KEY = 'hhtt.firstStepsSeen'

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
    { id: 'profile', done: named && Boolean(user?.public_profile), to: { name: 'profile-settings' } },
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

export function seenHere () {
  try { return localStorage.getItem(SEEN_KEY) === '1' } catch { return false }
}

export function markSeen () {
  try { localStorage.setItem(SEEN_KEY, '1') } catch { /* private mode */ }
}

export function hideHere () {
  try { localStorage.setItem(HIDDEN_KEY, '1') } catch { /* private mode: shows again next time */ }
}

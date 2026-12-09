// Badges a public profile can show (vocab: public_profile_service.BADGES), in
// the order the backend returns them. Each face is a small square crop of a
// woodblock print (src/assets/prints/badges/README.md), a placeholder until
// PixelLab badge art exists. Labels live in the locales as badge_<id>.
import foundingTester from '../assets/prints/badges/founding_tester.jpg'
import newUser from '../assets/prints/badges/new_user.jpg'
import joinedLeaderboard from '../assets/prints/badges/joined_leaderboard.jpg'
import firstQuiz from '../assets/prints/badges/first_quiz.jpg'
import firstSentence from '../assets/prints/badges/first_sentence.jpg'
import firstStrokeOrder from '../assets/prints/badges/first_stroke_order.jpg'

// Five badges (Emily, 2026-11-25); joined_leaderboard added so every
// Getting started step earns one (Emily, 2026-12-01). Why each was earned shows on hover/focus.
export const BADGE_ART = {
  founding_tester: foundingTester,
  new_user: newUser,
  joined_leaderboard: joinedLeaderboard,
  first_quiz: firstQuiz,
  first_sentence: firstSentence,
  first_stroke_order: firstStrokeOrder
}

// Rarest first, for showing a few badges in little room (leaderboard rows).
export const BADGE_RARITY = [
  'founding_tester',
  'first_stroke_order',
  'first_sentence',
  'first_quiz',
  'joined_leaderboard',
  'new_user'
]

export const rarestBadges = (ids = [], max = 5) =>
  BADGE_RARITY.filter((id) => ids.includes(id) && id in BADGE_ART).slice(0, max)

// Shown on the public profile: the four checklist badges, not new_user (auto-
// granted on sign-up and too wide for the badge row on small phones).
const PROFILE_BADGES = new Set(['founding_tester', 'first_quiz', 'first_sentence', 'first_stroke_order'])
export const knownBadges = (ids = []) => ids.filter((id) => PROFILE_BADGES.has(id))

// The Getting started checklist and its well-done message show every badge
// earned, New learner and On the leaderboard included (Emily, 2026-12-09).
export const allBadges = (ids = []) => BADGE_RARITY.slice().reverse().filter((id) => ids.includes(id))

/** The name a public profile shows, or null for "unnamed". */
export const publicName = (entry) => entry?.name || null

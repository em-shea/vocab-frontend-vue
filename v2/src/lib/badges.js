// Badges a learner can earn (vocab: public_profile_service.BADGES), in
// the order the backend returns them. Each face is a small square crop of a
// woodblock print (src/assets/prints/badges/README.md), a placeholder until
// PixelLab badge art exists. Labels live in the locales as badge_<id>.
import foundingTester from '../assets/prints/badges/founding_tester.jpg'
import newUser from '../assets/prints/badges/new_user.jpg'
import firstQuiz from '../assets/prints/badges/first_quiz.jpg'
import firstSentence from '../assets/prints/badges/first_sentence.jpg'
import firstStrokeOrder from '../assets/prints/badges/first_stroke_order.jpg'
import firstHero from '../assets/prints/badges/first_hero.jpg'

// Five badges (Emily, 2026-11-25), and First hero once one is revealed (Emily, 2026-12-27). On the leaderboard (2026-12-01) was dropped
// when everyone joined the leaderboard (Emily, 2026-12-10). Why each was earned shows on hover/focus.
export const BADGE_ART = {
  founding_tester: foundingTester,
  new_user: newUser,
  first_quiz: firstQuiz,
  first_sentence: firstSentence,
  first_stroke_order: firstStrokeOrder,
  first_hero: firstHero
}

// Rarest first, for showing a few badges in little room (leaderboard rows).
export const BADGE_RARITY = [
  'founding_tester',
  'first_hero',
  'first_stroke_order',
  'first_sentence',
  'first_quiz',
  'new_user'
]

export const rarestBadges = (ids = [], max = 5) =>
  BADGE_RARITY.filter((id) => ids.includes(id) && id in BADGE_ART).slice(0, max)

// The Getting started checklist and its well-done message show every badge
// earned, New learner included (Emily, 2026-12-09).
export const allBadges = (ids = []) => BADGE_RARITY.slice().reverse().filter((id) => ids.includes(id))

/** The name a leaderboard row shows, or null for "unnamed". */
export const publicName = (entry) => entry?.name || null

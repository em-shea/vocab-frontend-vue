import { describe, it, expect } from 'vitest'
import { firstSteps, allDone } from '../../src/lib/firstSteps'

const named = { user_alias: '小安', public_profile: true, activity: {} }
const ids = (steps) => steps.filter((s) => s.done).map((s) => s.id)

describe('firstSteps', () => {
  it('lists profile, quiz, sentence and stroke order in order', () => {
    expect(firstSteps({ user: {}, badges: [] }).map((s) => s.id)).toEqual(['profile', 'quiz', 'sentence', 'write'])
  })

  it('needs both a name and a public profile for the first step', () => {
    expect(ids(firstSteps({ user: { user_alias: 'Not set', public_profile: true }, badges: [] }))).toEqual([])
    expect(ids(firstSteps({ user: { user_alias: '小安' }, badges: [] }))).toEqual([])
    expect(ids(firstSteps({ user: named, badges: [] }))).toEqual(['profile'])
  })

  it('ticks practice steps from badges', () => {
    const steps = firstSteps({ user: named, badges: ['new_user', 'first_quiz', 'first_sentence', 'first_stroke_order'] })
    expect(allDone(steps)).toBe(true)
  })

  it('falls back to recent activity when there are no badges yet', () => {
    const user = { ...named, activity: { '2026-11-29': { review_words: [{ written: true }, { sentence: { sentence: '我好。' } }] } } }
    expect(ids(firstSteps({ user, quizzes: [{ id: 'q' }] }))).toEqual(['profile', 'quiz', 'sentence', 'write'])
  })

  it('leaves out switched-off features', () => {
    expect(firstSteps({ user: {}, badges: [], sentencesOn: false, writingOn: false }).map((s) => s.id)).toEqual(['profile', 'quiz'])
  })
})

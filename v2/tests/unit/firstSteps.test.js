import { describe, it, expect, beforeEach } from 'vitest'
import { firstSteps, allDone, modeHere, LIST_DAYS, DONE_DAYS } from '../../src/lib/firstSteps'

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

  it('gives every step a badge, joining the leaderboard included', () => {
    expect(firstSteps({ user: {}, badges: [] }).map((s) => s.badge)).toEqual(['joined_leaderboard', 'first_quiz', 'first_sentence', 'first_stroke_order'])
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

describe('modeHere: hides itself a few days after first shown', () => {
  const DAY = 24 * 60 * 60 * 1000
  const T0 = Date.UTC(2026, 11, 1)
  const todo = [{ id: 'quiz', done: false }]
  const done = [{ id: 'quiz', done: true }]
  beforeEach(() => localStorage.clear())

  it('keeps the unfinished list for two weeks after it first appeared, then nothing', () => {
    expect(LIST_DAYS).toBe(14)
    expect(modeHere({ steps: todo, now: T0 })).toBe('list')
    expect(modeHere({ steps: todo, now: T0 + 14 * DAY - 1 })).toBe('list')
    expect(modeHere({ steps: todo, now: T0 + 14 * DAY })).toBe('none')
  })

  it('gives the well-done message its own three days', () => {
    expect(DONE_DAYS).toBe(3)
    modeHere({ steps: todo, now: T0 })
    expect(modeHere({ steps: done, now: T0 + 2 * DAY })).toBe('done')
    expect(modeHere({ steps: done, now: T0 + 4 * DAY })).toBe('done')
    expect(modeHere({ steps: done, now: T0 + 5 * DAY })).toBe('none')
  })

  it('never shows the well-done message to someone who never saw the list here', () => {
    expect(modeHere({ steps: done, now: T0 })).toBe('none')
  })

  it('counts an older seen flag from now', () => {
    localStorage.setItem('hhtt.firstStepsSeen', '1')
    expect(modeHere({ steps: todo, now: Date.now() })).toBe('list')
    expect(Number(localStorage.getItem('hhtt.firstStepsSeen'))).toBeGreaterThan(1)
  })

  it('Hide wins', () => {
    localStorage.setItem('hhtt.firstStepsHidden', '1')
    expect(modeHere({ steps: todo, now: T0 })).toBe('none')
  })
})

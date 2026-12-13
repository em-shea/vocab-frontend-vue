import { describe, it, expect } from 'vitest'
import { gradeOf, combineResults } from '../../src/lib/writing'
import { makeQuestion, WRITING, resultsPayload } from '../../src/lib/quiz'

describe('writing test grades', () => {
  it('perfect needs every stroke right first time and no hints', () => {
    expect(gradeOf({ strokes: 6, clean: 6, hints: 0 })).toMatchObject({ percent: 100, grade: 'perfect', passed: true })
  })
  it('80% or more is great and passes', () => {
    expect(gradeOf({ strokes: 10, clean: 8, hints: 1 })).toMatchObject({ percent: 80, grade: 'great', passed: true })
  })
  it('50% or more is good, below that keep practicing; neither passes', () => {
    expect(gradeOf({ strokes: 10, clean: 5 })).toMatchObject({ grade: 'good', passed: false })
    expect(gradeOf({ strokes: 10, clean: 4 })).toMatchObject({ grade: 'practice', passed: false })
  })
  it('adds up a word across its characters', () => {
    const total = combineResults([{ strokes: 6, clean: 6, hints: 0, mistakes: 0 }, { strokes: 4, clean: 2, hints: 1, mistakes: 3 }])
    expect(total).toEqual({ strokes: 10, clean: 8, hints: 1, mistakes: 3 })
    expect(gradeOf(total).grade).toBe('great')
  })
})

describe('writing questions in quizzes', () => {
  const entry = (s) => ({ word: { word_id: s, simplified: s, pinyin: s, definition: `def ${s}` } })
  const words = ['爱', '好', '朋友', '学习', '图书馆', '中华人民'].map(entry)

  it('are only asked when switched on', () => {
    const always = () => 0 // random() < share every time
    expect(makeQuestion(words, { random: always }).type).not.toBe(WRITING)
    expect(makeQuestion(words, { writing: true, random: always }).type).toBe(WRITING)
  })
  it('use words of up to three characters, with no options', () => {
    for (let i = 0; i < 30; i++) {
      const q = makeQuestion(words, { writing: true, random: () => (i % 10) / 10 })
      if (q.type === WRITING) {
        expect([...q.answer.word.simplified].length).toBeLessThanOrEqual(3)
        expect(q.options).toEqual([])
      }
    }
  })
  it('are saved with answers "writing"', () => {
    const payload = resultsPayload({ listId: 'L', characterSet: 'simplified', range: 7, length: 1, answers: [{ answer: words[0], chosen: words[0], correct: true, type: WRITING }] })
    expect(payload.quiz_data[0].test_set).toEqual({ question: 'definition', answers: 'writing' })
  })
})

import { describe, it, expect, vi } from 'vitest'
import { existsSync } from 'node:fs'
import { heroIds, heroById, arrivals, nextHero, fitScale } from '../../src/lib/heroes'

const body = (heroes, next = {}, extra = {}) => ({
  enabled: true,
  heroes: heroes.map(([hero, opened]) => ({ hero, earned_on: '2026-12-26', opened })),
  next: { days: 0, days_needed: 3, days_left: 3, first: !heroes.length, ...next },
  ...extra
})

describe('the hero cards', () => {
  it('has the 18 launch heroes, each with text in both languages and all its art', () => {
    expect(heroIds).toHaveLength(18)
    for (const id of heroIds) {
      const h = heroById(id)
      for (const v of [h.sprite, h.battle, h.print, h.teaser, h.story.en, h.story.cn]) expect(v, id).toBeTruthy()
      // A quote is optional (Emily, 2026-12-26), but never half there.
      if (h.quote) for (const k of ['cn', 'pinyin', 'en', 'sourceEn', 'sourceCn']) expect(h.quote[k], `${id} ${k}`).toBeTruthy()
      expect(existsSync(`src/assets/prints/heroes/teasers/${id}.jpg`)).toBe(true)
    }
  })
  it('has one pinyin syllable per character in every fact and quote', () => {
    for (const id of heroIds) {
      const h = heroById(id)
      for (const part of [h.star, h.weapon, h.background, h.quote].filter(Boolean)) {
        expect(part.pinyin.replaceAll('/', ' ').trim().split(/\s+/).length, `${id} ${part.cn}`).toBe(part.cn.match(/[\u4e00-\u9fff]/g).length)
      }
    }
  })
})

describe('the stories', () => {
  it('name no other hero', () => {
    for (const id of heroIds) for (const other of heroIds.filter((o) => o !== id)) {
      expect(heroById(id).story.cn, id).not.toContain(heroById(other).name)
      expect(heroById(id).story.en, id).not.toContain(heroById(other).nameEn)
    }
  })
})

describe('arrivals', () => {
  it('numbers heroes in order and leaves out ones this build has no card for', () => {
    expect(arrivals(body([['lin-chong', true], ['someone-new', false], ['du-qian', false]])).map((h) => [h.n, h.id]))
      .toEqual([[1, 'lin-chong'], [3, 'du-qian']])
  })
  it('is empty while heroes are off', () => { expect(arrivals({ enabled: false })).toEqual([]) })
})

describe('the next-hero bar', () => {
  it('counts the practice days done', () => {
    expect(nextHero(body([['lin-chong', true]], { days: 1, days_left: 2 }))).toMatchObject({ filled: 1, needed: 3, left: 2, waiting: false })
  })
  it('is full on the day a hero arrives, until it is opened', () => {
    expect(nextHero(body([['lin-chong', false]]))).toMatchObject({ filled: 3, waiting: true })
    expect(nextHero(body([['lin-chong', true]]))).toMatchObject({ filled: 0, waiting: false })
  })
  it('counts on toward the next one while an earlier hero still waits', () => {
    expect(nextHero(body([['lin-chong', false]], { days: 2, days_left: 1 }))).toMatchObject({ filled: 2, waiting: true })
  })
})

describe('replaying a reveal', () => {
  it.each([['staging', true], ['production', false]])('in a %s build: %s', async (mode, expected) => {
    vi.resetModules()
    vi.stubEnv('MODE', mode)
    expect((await import('../../src/lib/heroes')).canReplay).toBe(expected)
    vi.unstubAllEnvs()
  })
})

describe('the size of a hero on a small card', () => {
  it.each([[224, 261, 1, 5], [224, 261, 2, 5.5], [149, 159, 3, 10 / 3], [60, 400, 1, 1], [0, 0, 1, 1]])('fits %i by %i at %ix', (w, h, dpr, k) => {
    expect(fitScale(w, h, dpr)).toBeCloseTo(k)
  })
})

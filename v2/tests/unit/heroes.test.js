import { describe, it, expect, vi } from 'vitest'
import { existsSync } from 'node:fs'
import { heroIds, heroById, arrivals, nextHero } from '../../src/lib/heroes'

const body = (heroes, next = {}, extra = {}) => ({
  enabled: true,
  heroes: heroes.map(([hero, opened]) => ({ hero, earned_on: '2026-12-26', opened })),
  next: { days: 0, days_needed: 4, days_left: 4, first: !heroes.length, ...next },
  ...extra
})

describe('the hero cards', () => {
  it('has the 18 launch heroes, each with text in both languages and all its art', () => {
    expect(heroIds).toHaveLength(18)
    for (const id of heroIds) {
      const h = heroById(id)
      for (const v of [h.sprite, h.battle, h.print, h.teaser, h.story.en, h.story.cn, h.quote.cn, h.quote.en]) expect(v, id).toBeTruthy()
      expect(existsSync(`src/assets/prints/heroes/teasers/${id}.jpg`)).toBe(true)
    }
  })
  it('has one pinyin syllable per character in every fact and quote', () => {
    for (const id of heroIds) {
      const h = heroById(id)
      for (const part of [h.star, h.weapon, h.background, h.quote]) {
        expect(part.pinyin.replaceAll('/', ' ').trim().split(/\s+/).length, `${id} ${part.cn}`).toBe(part.cn.match(/[\u4e00-\u9fff]/g).length)
      }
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
  it('fills a box for each practice day', () => {
    expect(nextHero(body([['lin-chong', true]], { days: 1, days_left: 3 }))).toMatchObject({ filled: 1, needed: 4, left: 3, waiting: false })
  })
  it('is full on the day a hero arrives, until it is opened', () => {
    expect(nextHero(body([['lin-chong', false]]))).toMatchObject({ filled: 4, waiting: true })
    expect(nextHero(body([['lin-chong', true]]))).toMatchObject({ filled: 0, waiting: false })
  })
  it('counts on toward the next one while an earlier hero still waits', () => {
    expect(nextHero(body([['lin-chong', false]], { days: 2, days_left: 2 }))).toMatchObject({ filled: 2, waiting: true })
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

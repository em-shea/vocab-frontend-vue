import { describe, it, expect } from 'vitest'
import { subscribedLists, chooseList } from '../../src/lib/activeList'

const SUBS = [
  { list_id: 'a', list_name: 'HSK Level 1', character_set: 'simplified', status: 'subscribed' },
  { list_id: 'a', list_name: 'HSK Level 1', character_set: 'traditional', status: 'subscribed' },
  { list_id: 'b', list_name: 'HSK Level 3', character_set: 'simplified' },
  { list_id: 'c', list_name: 'HSK Level 5', character_set: 'simplified', status: 'unsubscribed' }
]

describe('active practice list', () => {
  it('lists each subscribed list once, leaving out unsubscribed ones', () => {
    expect(subscribedLists(SUBS).map((l) => l.list_id)).toEqual(['a', 'b'])
    expect(subscribedLists(undefined)).toEqual([])
  })

  it('opens the linked list, else the last used, else the first', () => {
    const lists = subscribedLists(SUBS)
    expect(chooseList(lists, { wanted: 'b', stored: 'a' })).toBe('b')
    expect(chooseList(lists, { wanted: 'c', stored: 'b' })).toBe('b')
    expect(chooseList(lists, { wanted: 'zzz', stored: 'zzz' })).toBe('a')
    expect(chooseList([], { wanted: 'a' })).toBe(null)
  })
})

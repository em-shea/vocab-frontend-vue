// The list the practice pages (quiz, sentences, stroke order) work on
// (Emily, 2026-11-29). Signed in, each page offers only the lists the learner
// is subscribed to, picked from a drop-down at the top of the page when there
// is more than one. The choice is shared by the pages and kept on this device,
// so picking HSK 3 on the quiz also opens Sentences on HSK 3.

const KEY = 'hhtt.activeList'

/** Subscribed lists, one entry per list (a list taken in both sets counts once). */
export function subscribedLists (subscriptions = []) {
  const seen = new Set()
  const lists = []
  for (const sub of subscriptions ?? []) {
    if (!sub?.list_id || sub.status === 'unsubscribed' || seen.has(sub.list_id)) continue
    seen.add(sub.list_id)
    lists.push({ list_id: sub.list_id, list_name: sub.list_name ?? '' })
  }
  return lists
}

/** The list to open: the one asked for (a link), else the last one used, else the first. */
export function chooseList (lists = [], { wanted = null, stored = null } = {}) {
  const ids = lists.map((l) => l.list_id)
  if (wanted && ids.includes(wanted)) return wanted
  if (stored && ids.includes(stored)) return stored
  return ids[0] ?? null
}

export function storedList () {
  try { return localStorage.getItem(KEY) } catch { return null }
}

export function storeList (listId) {
  try { localStorage.setItem(KEY, listId) } catch { /* private mode: not kept */ }
}

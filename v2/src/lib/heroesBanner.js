// The one-time banner on the profile that says heroes have arrived (Emily,
// 2027-01-01). For people who were here before: brand new learners hear about
// heroes from Getting started. It stays until they act on it, put it away or meet
// their first hero, on this device; its animation plays only the first time.
const DONE_KEY = 'hhtt.heroesBannerDone'
const PLAYED_KEY = 'hhtt.heroesBannerPlayed'
const NEW_LEARNER_DAYS = 2

const read = (key) => { try { return localStorage.getItem(key) === '1' } catch { return false } }
const write = (key) => { try { localStorage.setItem(key, '1') } catch { /* private mode: shows again next time */ } }

export function bannerDue ({ heroes, user, now = Date.now() }) {
  if (!heroes?.enabled || read(DONE_KEY)) return false
  if ((heroes.heroes ?? []).some((h) => h.opened)) return false
  const joined = new Date(user?.date_created ?? '').getTime()
  return !(now - joined < NEW_LEARNER_DAYS * 86400000)
}

export const bannerDone = () => write(DONE_KEY)

/** True the first time it is asked on this device. */
export function firstPlay () {
  if (read(PLAYED_KEY)) return false
  write(PLAYED_KEY)
  return true
}

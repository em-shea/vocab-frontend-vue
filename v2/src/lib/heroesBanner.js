// The one-time announcement on the profile that heroes are here (Emily,
// 2027-01-01). Only for people who joined before heroes started: to anyone newer
// they are just part of the app, and the About page tells them about it. It stays
// until they use it, put it away or meet their first hero, on this device; it
// opens as a pop-up only the first time.
const DONE_KEY = 'hhtt.heroesBannerDone'
const PLAYED_KEY = 'hhtt.heroesBannerPlayed'

const read = (key) => { try { return localStorage.getItem(key) === '1' } catch { return false } }
const write = (key) => { try { localStorage.setItem(key, '1') } catch { /* private mode: shows again next time */ } }

export function bannerDue ({ heroes, user }) {
  if (!heroes?.enabled || !heroes.started_on || read(DONE_KEY)) return false
  if ((heroes.heroes ?? []).some((h) => h.opened)) return false
  // Both are dates like 2027-01-09. The oldest accounts may have none.
  return (user?.date_created ?? '').slice(0, 10) < heroes.started_on
}

export const bannerDone = () => write(DONE_KEY)

/** True the first time it is asked on this device. */
export function firstPlay () {
  if (read(PLAYED_KEY)) return false
  write(PLAYED_KEY)
  return true
}

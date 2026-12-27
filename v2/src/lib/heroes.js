import heroes from '../data/heroes.json'

// The heroes that can join, with their card text and art. The backend
// (vocab: heroes_service.ORDER) decides who joins and when; it knows them only
// by id ("lin-chong"). A new hero needs an entry in data/heroes.json and four
// images named after that id: sprites/<id>-idle-card.png and -battle.png, and
// prints/heroes/<id>.jpg and teasers/<id>.jpg (a crop WITHOUT the print's name
// panel, since it shows before the reveal).
const urls = (files) => Object.fromEntries(Object.entries(files).map(([path, url]) => [path.split('/').pop().replace(/(-idle-card|-battle)?\.\w+$/, ''), url]))
const idle = urls(import.meta.glob('../assets/sprites/*-idle-card.png', { eager: true, import: 'default', query: '?url' }))
const battle = urls(import.meta.glob('../assets/sprites/*-battle.png', { eager: true, import: 'default', query: '?url' }))
const prints = urls(import.meta.glob('../assets/prints/heroes/*.jpg', { eager: true, import: 'default', query: '?url' }))
const teasers = urls(import.meta.glob('../assets/prints/heroes/teasers/*.jpg', { eager: true, import: 'default', query: '?url' }))

const printCredit = {
  en: 'Utagawa Kuniyoshi, One Hundred and Eight Heroes of the Popular Water Margin, c. 1827–1830. Public domain.',
  cn: '歌川国芳，《通俗水浒传豪杰百八人之一个》，约 1827–1830 年。公有领域。'
}

const byId = Object.fromEntries(heroes.map(({ art, ...hero }) => [hero.id, {
  ...hero,
  ...art,
  frameMs: 80,
  battleMs: 70,
  sprite: idle[hero.id],
  battle: battle[hero.id],
  print: prints[hero.id],
  teaser: teasers[hero.id],
  printCredit
}]))

/** Replaying a reveal is for testing: staging and local only, never the live site. */
export const canReplay = import.meta.env.MODE !== 'production'

export const heroIds = Object.keys(byId)
/** The hero as HeroCard takes it, or null for one this build doesn't know yet. */
export const heroById = (id) => byId[id] ?? null

/**
 * GET /heroes as the screens use it. Each joined hero gets its card (`hero`),
 * its number in order of arrival (`n`, from 1: the reveal's address, so the
 * link doesn't give the name away) and whether it has been opened. Heroes this
 * build has no card for are left out, but keep their number.
 */
export function arrivals (body) {
  return (body?.heroes ?? [])
    .map((h, i) => ({ id: h.hero, n: i + 1, earnedOn: h.earned_on, opened: Boolean(h.opened), hero: heroById(h.hero) }))
    .filter((h) => h.hero)
}

/** What the "Your next hero" bar shows. */
export function nextHero (body) {
  const needed = body?.next?.days_needed ?? 3
  const days = body?.next?.days ?? 0
  const waiting = arrivals(body).some((h) => !h.opened)
  // The day a hero arrives the count is already back at 0: show the bar full
  // while that hero waits to be opened.
  const full = waiting && days === 0
  return {
    needed,
    filled: full ? needed : days,
    left: body?.next?.days_left ?? needed,
    waiting,
    first: Boolean(body?.next?.first),
    done: Boolean(body?.all_joined)
  }
}

/**
 * How large to draw a sprite in a space (CSS px). The widest hero is 42 sprite
 * pixels across and the tallest reaches 45 up from the sheet's foot; a weapon
 * may lean a little into the card's padding. Rounded down so that each sprite
 * pixel covers whole screen pixels and stays crisp.
 */
export function fitScale (width, height, dpr = window.devicePixelRatio || 1) {
  const fit = Math.min((width + 12) / 42, height / 46)
  return Math.max(1, Math.floor(fit * dpr) / dpr)
}

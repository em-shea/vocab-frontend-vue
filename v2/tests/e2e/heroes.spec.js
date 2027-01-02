import { test, expect } from '@playwright/test'
import { mockBackend, signedIn, heroesBody, LEADERBOARD, QUIZ_REVIEW, userActivity } from './support/backend'

// Earning and collecting heroes (Emily, 2026-12-26).
test.beforeEach(async ({ page }) => { await signedIn(page) })
// Reduced motion shows the whole card at once, so a reveal doesn't take ten seconds.
const calm = (page) => page.emulateMedia({ reducedMotion: 'reduce' })

test('nothing about heroes shows while they are off, or when they fail to load', async ({ page }) => {
  for (const options of [{}, { heroesFail: true }]) {
    await mockBackend(page, options)
    await page.goto('/profile')
    await expect(page.getByRole('heading', { name: /Today's words?/ })).toBeVisible()
    await expect(page.getByRole('link', { name: /Inbox/ })).toHaveCount(0)
    await expect(page.getByRole('heading', { name: /next hero|first hero/ })).toHaveCount(0)
  }
})

test('on the last day the banner says to practice today, until today is done', async ({ page }) => {
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'], days: 2 }) })
  await page.goto('/profile')
  await expect(page.getByRole('heading', { name: 'Practice today to reveal a new hero' })).toBeVisible()
})

test('the profile bar says how many practice days are left', async ({ page }) => {
  // Practiced today already, so the last day is tomorrow at the earliest.
  await mockBackend(page, { heroes: { ...heroesBody({ joined: ['lin-chong'], days: 2 }), practiced_today: true } })
  await page.goto('/profile')
  await expect(page.getByRole('img', { name: '2 of 3 practice days' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Your next hero arrives in 1 practice day', exact: true })).toBeVisible()
  // The bar fills to two thirds once it is on screen.
  await page.locator('.next__bar').scrollIntoViewIfNeeded()
  await expect.poll(() => page.locator('.next__fill').evaluate((el) => Math.round((100 * el.offsetWidth) / el.parentElement.clientWidth))).toBe(67)
  await expect(page.getByRole('heading', { name: 'Heroes', exact: true })).toBeVisible()
  await page.getByRole('link', { name: 'Heroes', exact: true }).click()
  await expect(page.getByRole('heading', { name: '1 of 108 heroes gathered' })).toBeVisible()
})

// Without this, a hero arriving looks like the count jumping from 1 back to 3.
test('the banner says how many heroes are waiting to be revealed', async ({ page }) => {
  await calm(page)
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong', 'du-qian', 'song-wan'], unopened: 2 }) })
  await page.goto('/profile')
  const banner = page.locator('.next')
  await expect(banner.getByText('2 new heroes arrived')).toBeVisible()
  await expect(banner.getByRole('heading', { name: 'Your next hero arrives in 3 practice days' })).toBeVisible()
  await banner.getByRole('link', { name: 'Reveal hero' }).click()
  await expect(page.getByRole('heading', { name: 'Du Qian joined you' })).toBeVisible()
  await page.getByRole('link', { name: 'Return to gallery' }).click()
  // In the gallery the cards to turn over are right below, so no button.
  await expect(banner.getByText('1 new hero arrived', { exact: true })).toBeVisible()
  await expect(banner.getByRole('link')).toHaveCount(0)
})

test('a new hero goes from the inbox, through the reveal, to the collection', async ({ page }) => {
  await calm(page)
  const backend = await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong', 'du-qian'], unopened: 1 }) })
  await page.goto('/profile')
  await expect(page.getByRole('heading', { name: 'Your next hero arrives in 3 practice days' })).toBeVisible()
  await page.getByRole('link', { name: 'Inbox, 1 new' }).click()
  // The name stays secret until the reveal, in the page and in the address.
  await expect(page.getByRole('heading', { name: 'Inbox' })).toBeVisible()
  await expect(page.locator('main')).not.toContainText('Du Qian')
  await page.getByRole('link', { name: /A new hero arrived/ }).click()
  await expect(page).toHaveURL(/\/new-hero\/2/)
  await expect(page.getByRole('heading', { name: 'Du Qian joined you' })).toBeVisible()
  await expect.poll(() => backend.api.filter((c) => c.method === 'POST' && c.path === '/heroes').map((c) => c.body)).toEqual([{ hero: 'du-qian' }])
  await expect(page.getByRole('link', { name: 'Inbox', exact: true })).toBeVisible()
  await page.getByRole('link', { name: 'Return to gallery' }).click()
  await expect(page.getByRole('heading', { name: '2 of 108 heroes gathered' })).toBeVisible()
})

test('heroes not met yet wait face down in the gallery', async ({ page }) => {
  await calm(page)
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong', 'du-qian', 'song-wan'], unopened: 2 }) })
  await page.goto('/heroes')
  await expect(page.getByRole('heading', { name: '1 of 108 heroes gathered' })).toBeVisible()
  const backs = page.getByRole('link', { name: 'Reveal hero' })
  await expect(backs).toHaveCount(2)
  await expect(page.locator('main')).not.toContainText(/Du Qian|Song Wan/)
  await backs.first().click()
  await expect(page.getByRole('heading', { name: 'Du Qian joined you' })).toBeVisible()
  await page.getByRole('link', { name: 'Return to gallery' }).click()
  await expect(page.getByRole('heading', { name: '2 of 108 heroes gathered' })).toBeVisible()
  await expect(backs).toHaveCount(1)
})

test('leaving before the card is turned over keeps the hero waiting', async ({ page }) => {
  const backend = await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'], unopened: 1 }) })
  await page.goto('/new-hero/1')
  await expect(page.getByRole('button', { name: 'Reveal hero' })).toBeVisible()
  // Face down, the hero isn't given away to a screen reader either.
  await expect(page.getByRole('heading', { name: /Lin Chong|林冲/ })).toHaveCount(0)
  await page.goto('/heroes')
  await expect(page.getByRole('heading', { name: '0 of 108 heroes gathered' })).toBeVisible()
  expect(backend.api.filter((c) => c.method === 'POST' && c.path === '/heroes')).toEqual([])
})

test('turning the card over plays the reveal through to the card', async ({ page }) => {
  const backend = await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'], unopened: 1 }) })
  await page.goto('/new-hero/1')
  await page.getByRole('button', { name: 'Reveal hero' }).click()
  await expect(page.getByRole('heading', { name: 'Lin Chong joined you' })).toBeVisible({ timeout: 15000 })
  expect(backend.api.some((c) => c.method === 'POST' && c.path === '/heroes')).toBe(true)
})

test('the next-hero button counts the heroes left, but not a single one', async ({ page }) => {
  await calm(page)
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong', 'du-qian', 'song-wan'], unopened: 3 }) })
  await page.goto('/new-hero/1')
  await page.getByRole('link', { name: 'Reveal next hero (2)', exact: true }).click()
  await page.getByRole('link', { name: 'Reveal next hero', exact: true }).click()
  await expect(page.getByRole('link', { name: 'Return to gallery' })).toBeVisible()
  await expect(page.getByRole('link', { name: /Reveal next hero/ })).toHaveCount(0)
})

test('Back after several reveals leads to the gallery, not the hero before', async ({ page }) => {
  await calm(page)
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong', 'du-qian', 'song-wan'], unopened: 3 }) })
  await page.goto('/profile')
  await popup(page).getByRole('button', { name: 'Close' }).click() // nobody met yet
  await page.getByRole('link', { name: 'Heroes', exact: true }).click()
  await expect(page).toHaveURL(/\/heroes$/) // the profile has a Reveal hero button too
  await page.getByRole('link', { name: 'Reveal hero' }).first().click()
  await page.getByRole('link', { name: 'Reveal next hero (2)' }).click()
  await expect(page.getByRole('heading', { name: 'Du Qian joined you' })).toBeVisible()
  await page.getByRole('link', { name: 'Back', exact: true }).click()
  await expect(page).toHaveURL(/\/heroes$/)
  await expect(page.getByRole('heading', { name: '2 of 108 heroes gathered' })).toBeVisible()
  await expect(page.getByRole('dialog')).toHaveCount(0)
  // Return to gallery leaves no reveal behind it either.
  await page.getByRole('link', { name: 'Reveal hero' }).click()
  await page.getByRole('link', { name: 'Return to gallery' }).click()
  await expect(page.getByRole('heading', { name: '3 of 108 heroes gathered' })).toBeVisible()
  await page.getByRole('link', { name: 'Back', exact: true }).click()
  await expect(page).toHaveURL(/\/profile/)
})

test('from the inbox, Back returns to the inbox and Return to gallery still works', async ({ page }) => {
  await calm(page)
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong', 'du-qian', 'song-wan'], unopened: 3 }) })
  await page.goto('/inbox')
  await page.getByRole('link', { name: /A new hero arrived/ }).last().click()
  await page.getByRole('link', { name: 'Reveal next hero (2)' }).click()
  await page.getByRole('link', { name: 'Back', exact: true }).click()
  await expect(page).toHaveURL(/\/inbox/)
  await page.getByRole('link', { name: /A new hero arrived/ }).click()
  await page.getByRole('link', { name: 'Return to gallery' }).click()
  await expect(page.getByRole('heading', { name: '3 of 108 heroes gathered' })).toBeVisible()
  await page.getByRole('link', { name: 'Back', exact: true }).click()
  await expect(page).toHaveURL(/\/inbox/)
})

test('Reveal in the gallery turns the card over without a second tap', async ({ page }) => {
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'], unopened: 1 }) })
  await page.goto('/heroes')
  await page.getByRole('link', { name: 'Reveal hero' }).click()
  await expect(page.locator('.card--turning')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Lin Chong joined you' })).toBeVisible({ timeout: 15000 })
})

test('a card opens from the collection, turns over, and Back closes it', async ({ page }) => {
  await calm(page)
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong', 'du-qian'] }) })
  await page.goto('/heroes')
  await page.getByRole('button', { name: "Open Lin Chong's card" }).click()
  const card = page.getByRole('dialog', { name: 'Lin Chong' })
  await expect(card).toBeVisible()
  await card.getByRole('button', { name: 'Flip card' }).first().click()
  await expect(card.getByText(/A corrupt official's son/)).toBeVisible()
  await page.goBack()
  await expect(card).toHaveCount(0)
  await expect(page).toHaveURL(/\/heroes/)
})

test('the turn icon sits in the same spot on both sides, clear of the text', async ({ page }) => {
  await calm(page)
  // One hero with a quote on the back, one with only a story.
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong', 'du-qian'] }) })
  for (const name of ['Lin Chong', 'Du Qian']) {
    await page.goto('/heroes')
    await page.getByRole('button', { name: `Open ${name}'s card` }).click()
    const card = page.getByRole('dialog', { name })
    const front = await card.locator('.flipicon--front').boundingBox()
    await card.locator('.flipicon--front').click()
    const icon = card.locator('.flipicon--back')
    await expect(icon).toBeVisible()
    const back = await icon.boundingBox()
    expect(Math.abs(back.x - front.x), name).toBeLessThanOrEqual(1)
    expect(Math.abs(back.y - front.y), name).toBeLessThanOrEqual(1)
    const under = await card.locator('.face--back').evaluate((face) => {
      const i = face.querySelector('.flipicon--back').getBoundingClientRect()
      const words = document.createTreeWalker(face.querySelector('.plate--back'), NodeFilter.SHOW_TEXT)
      const range = document.createRange()
      let low = 0
      let hit = false
      while (words.nextNode()) {
        range.selectNodeContents(words.currentNode)
        for (const r of range.getClientRects()) {
          low = Math.max(low, r.bottom)
          if (r.width > 1 && r.right > i.left + 3 && r.bottom > i.top + 4 && r.top < i.bottom - 4) hit = true
        }
      }
      return { hit, fits: low <= face.getBoundingClientRect().bottom }
    })
    expect(under, name).toEqual({ hit: false, fits: true })
  }
})

test('Getting started promises the first hero', async ({ page }) => {
  await mockBackend(page, { heroes: heroesBody() })
  await page.goto('/profile')
  await expect(page.getByText('Finish all three to meet your first hero.')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Your first hero arrives in 3 practice days' })).toBeVisible()
})

test('the old story page address leads to the home page', async ({ page }) => {
  await mockBackend(page, {})
  await page.goto('/water-margin')
  await expect(page).toHaveURL(/\/$/)
})

test('heroes stand still in the collection and move on the open card', async ({ page }) => {
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong', 'du-qian'] }) })
  await page.goto('/heroes')
  const moving = (root) => root.evaluate((el) => el.getAnimations({ subtree: true }).length)
  await expect(page.locator('.mini')).toHaveCount(2)
  expect(await moving(page.locator('.heroes__grid'))).toBe(0)
  await page.getByRole('button', { name: "Open Lin Chong's card" }).click()
  await expect.poll(() => moving(page.getByRole('dialog', { name: 'Lin Chong' }))).toBeGreaterThan(0)
})

test('opening a hero from the gallery plays their battle move once, each time', async ({ page }) => {
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'] }) })
  await page.goto('/heroes')
  const sprite = page.getByRole('dialog').locator('.sprite')
  for (let i = 0; i < 2; i++) {
    await page.getByRole('button', { name: /Lin Chong/ }).click()
    await expect(sprite).toHaveClass(/sprite--battle/)
    await expect(sprite).not.toHaveClass(/sprite--battle/, { timeout: 10000 })
    await expect(sprite).toHaveClass(/sprite--tappable/)
    await page.getByRole('button', { name: 'Close' }).click()
  }
})

test('with reduced motion a hero opens without the battle move', async ({ page }) => {
  await calm(page)
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'] }) })
  await page.goto('/heroes?hero=lin-chong')
  await expect(page.getByRole('dialog').locator('.sprite')).toHaveClass(/sprite--tappable/)
})

test('on staging a reveal can be replayed without touching the account', async ({ page }) => {
  test.slow() // the reveal takes about ten seconds
  const backend = await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'] }) })
  await page.goto('/heroes?hero=lin-chong')
  await page.getByRole('link', { name: 'Replay reveal (staging)' }).click()
  await page.getByRole('button', { name: 'Reveal hero' }).click()
  await expect(page.getByRole('heading', { name: 'Lin Chong joined you' })).toBeVisible({ timeout: 20000 })
  await page.getByRole('button', { name: 'Replay again (staging)' }).click()
  await expect(page.getByRole('button', { name: 'Reveal hero' })).toBeVisible()
  expect(backend.api.some((c) => c.method === 'POST' && c.path === '/heroes')).toBe(false)
})

test('the leaderboard has a Heroes column only once the backend counts them', async ({ page }) => {
  const column = page.locator('.board__heroes')
  await mockBackend(page, {})
  await page.goto('/leaderboard')
  await expect(page.locator('.board__badges').first()).toBeVisible()
  await expect(column).toHaveCount(0)
  await mockBackend(page, { leaderboard: { ...LEADERBOARD, entries: LEADERBOARD.entries.map((e, i) => ({ ...e, heroes: [18, 4, 0][i] })) } })
  await page.goto('/leaderboard')
  await expect(column).toHaveText(['Heroes: 18', 'Heroes: 4', 'Heroes: 0'])
})

test('the gallery says who the heroes are, with a link to the novel', async ({ page }) => {
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'] }) })
  await page.goto('/heroes')
  await expect(page.getByText('Liangshan, a mountain stronghold deep in the marshes')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Water Margin', exact: true })).toHaveAttribute('href', 'https://en.wikipedia.org/wiki/Water_Margin')
})

// One thing at a time on the quiz results (2027-01-01).
test('quiz results show a hero who arrived, or else the countdown, never both', async ({ page }) => {
  for (const unopened of [1, 0]) {
    await mockBackend(page, { review: QUIZ_REVIEW, heroes: heroesBody({ joined: ['lin-chong', 'du-qian'], unopened }) })
    await page.goto('/quiz?ques=5')
    for (let i = 0; i < 5; i++) {
      const option = page.locator('.option').first()
      const giveUp = page.locator('.question__giveup')
      await option.or(giveUp).first().click()
      await page.locator('.question__after button').first().click()
    }
    await expect(page.getByRole('link', { name: 'Reveal hero' })).toHaveCount(unopened)
    await expect(page.getByRole('heading', { name: /Your next hero arrives/ })).toHaveCount(1 - unopened)
    await expect(page.locator('main').getByRole('link', { name: 'Your profile' })).toHaveCount(0)
  }
})

// Everyone starts with no heroes (Emily, 2027-01-01).
const beforeFirst = { ...heroesBody(), next: { days: 0, days_needed: 1, days_left: 1, first: true } }
const launch = (page) => page.getByRole('region', { name: 'New: practice Chinese, gather the 108 heroes of Liangshan' })

const popup = (page) => page.getByRole('dialog', { name: 'New: practice Chinese, gather the 108 heroes of Liangshan' })

test('someone here before heroes gets the pop-up once, then a banner to the gallery, then what heroes are', async ({ page }) => {
  await calm(page)
  await mockBackend(page, { heroes: beforeFirst })
  await page.goto('/profile')
  await expect(popup(page)).toBeVisible()
  await popup(page).getByRole('button', { name: 'Close' }).click()
  await expect(popup(page)).toHaveCount(0)
  await expect(launch(page)).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Practice today to meet your first hero' })).toBeVisible()
  await expect(page.getByText('Practice Chinese to gather')).toHaveCount(0) // the banner leads to it
  await page.reload()
  await expect(launch(page)).toBeVisible()
  await expect(popup(page)).toHaveCount(0)
  await launch(page).getByRole('link', { name: 'Learn more' }).click()
  await expect(page).toHaveURL(/\/heroes/)
  await expect(page.getByText('A new hero joins you here for every three days')).toBeVisible()
  await page.goto('/profile')
  await expect(page.getByText('Practice Chinese to gather')).toBeVisible()
  await expect(launch(page)).toHaveCount(0)
  await page.getByRole('link', { name: 'Learn more' }).click()
  await expect(page).toHaveURL(/\/heroes/)
})

test('Escape and a tap outside close the pop-up too, and the banner can be put away', async ({ page }) => {
  await mockBackend(page, { heroes: beforeFirst })
  await page.goto('/profile?heroes-banner=1')
  await expect(popup(page)).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(popup(page)).toHaveCount(0)
  await page.goto('/profile?heroes-banner=1')
  await expect(popup(page)).toBeVisible()
  await page.mouse.click(5, 5)
  await expect(popup(page)).toHaveCount(0)
  await launch(page).getByRole('button', { name: 'Close' }).click()
  await expect(launch(page)).toHaveCount(0)
})

test('with a hero already waiting, the pop-up leads to the reveal', async ({ page }) => {
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'], unopened: 1 }) })
  await page.goto('/profile')
  await expect(popup(page).getByRole('link', { name: 'Learn more' })).toHaveCount(0)
  await popup(page).getByRole('link', { name: 'Reveal hero' }).click()
  await expect(page).toHaveURL(/\/new-hero\/1/)
})

test('the heroes in the pop-up keep taking turns', async ({ page }) => {
  await mockBackend(page, { heroes: beforeFirst })
  await page.goto('/profile')
  const on = popup(page).locator('.parade__hero')
  await expect(on).toHaveAttribute('data-hero', 'lin-chong')
  await expect(on).toHaveAttribute('data-hero', 'lu-zhishen')
  await expect(on).toHaveAttribute('data-hero', 'hu-sanniang')
})

test('no announcement for someone who joined since heroes started, or once a hero is met', async ({ page }) => {
  const isNew = { ...userActivity(), date_created: '2026-12-26T08:00:00' } // the day they started
  await mockBackend(page, { heroes: heroesBody(), userActivity: isNew })
  await page.goto('/profile')
  await expect(page.getByText('Practice Chinese to gather')).toBeVisible()
  await expect(launch(page)).toHaveCount(0)
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'] }) })
  await page.goto('/profile')
  await expect(page.getByRole('heading', { name: /next hero/ })).toBeVisible()
  await expect(launch(page)).toHaveCount(0)
  await expect(page.getByText('Practice Chinese to gather')).toHaveCount(0)
})

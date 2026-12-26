import { test, expect } from '@playwright/test'
import { mockBackend, signedIn, heroesBody, QUIZ_REVIEW } from './support/backend'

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

test('the profile bar says how many practice days are left', async ({ page }) => {
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'], days: 3 }) })
  await page.goto('/profile')
  await expect(page.getByRole('img', { name: '3 of 4 practice days' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Your next hero arrives in 1 practice day', exact: true })).toBeVisible()
  // The bar fills to three quarters once it is on screen.
  await page.locator('.next__bar').scrollIntoViewIfNeeded()
  await expect.poll(() => page.locator('.next__fill').evaluate((el) => Math.round((100 * el.offsetWidth) / el.parentElement.clientWidth))).toBe(75)
  await expect(page.getByRole('heading', { name: 'Heroes', exact: true })).toBeVisible()
  await page.getByRole('link', { name: 'Heroes gallery' }).click()
  await expect(page.getByRole('heading', { name: '1 of 18 heroes gathered' })).toBeVisible()
})

test('a new hero goes from the inbox, through the reveal, to the collection', async ({ page }) => {
  await calm(page)
  const backend = await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong', 'du-qian'], unopened: 1 }) })
  await page.goto('/profile')
  await expect(page.getByRole('heading', { name: 'A new hero is waiting in your inbox' })).toBeVisible()
  await page.getByRole('link', { name: 'Inbox, 1 new' }).click()
  // The name stays secret until the reveal, in the page and in the address.
  await expect(page.getByRole('heading', { name: 'Inbox' })).toBeVisible()
  await expect(page.locator('main')).not.toContainText('Du Qian')
  await page.getByRole('link', { name: /Click to open your new hero/ }).click()
  await expect(page).toHaveURL(/\/new-hero\/2/)
  await expect(page.getByRole('heading', { name: 'Du Qian joins you' })).toBeVisible()
  await expect.poll(() => backend.api.filter((c) => c.method === 'POST' && c.path === '/heroes').map((c) => c.body)).toEqual([{ hero: 'du-qian' }])
  await expect(page.getByRole('link', { name: 'Inbox', exact: true })).toBeVisible()
  await page.getByRole('link', { name: 'Go to your heroes' }).click()
  await expect(page.getByRole('heading', { name: '2 of 18 heroes gathered' })).toBeVisible()
})

test('leaving before the doors open keeps the hero waiting', async ({ page }) => {
  const backend = await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'], unopened: 1 }) })
  await page.goto('/new-hero/1')
  await expect(page.getByRole('button', { name: 'Reveal hero' })).toBeVisible()
  await page.goto('/heroes')
  await expect(page.getByRole('heading', { name: '0 of 18 heroes gathered' })).toBeVisible()
  expect(backend.api.filter((c) => c.method === 'POST' && c.path === '/heroes')).toEqual([])
})

test('opening the doors plays the reveal through to the card', async ({ page }) => {
  const backend = await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'], unopened: 1 }) })
  await page.goto('/new-hero/1')
  await page.getByRole('button', { name: 'Reveal hero' }).click()
  await expect(page.getByRole('heading', { name: 'Lin Chong joins you' })).toBeVisible({ timeout: 15000 })
  expect(backend.api.some((c) => c.method === 'POST' && c.path === '/heroes')).toBe(true)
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

test('Getting started promises the first hero', async ({ page }) => {
  await mockBackend(page, { heroes: heroesBody() })
  await page.goto('/profile')
  await expect(page.getByText('Finish all three to meet your first hero.')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Your first hero arrives in 4 practice days' })).toBeVisible()
})

test('the collection leads to the Water Margin story and back', async ({ page }) => {
  await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'] }) })
  await page.goto('/heroes')
  await page.getByRole('link', { name: 'Read the story of the Water Margin heroes' }).click()
  await expect(page.getByRole('heading', { name: 'The story of Water Margin' })).toBeVisible()
  await page.getByRole('link', { name: 'Your heroes' }).click()
  await expect(page).toHaveURL(/\/heroes/)
})

test('the Water Margin story opens signed out, with no hero talk while heroes are off', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ baseURL })
  const page = await context.newPage()
  await mockBackend(page, {})
  await page.goto('/water-margin')
  await expect(page.getByRole('heading', { name: 'The sealed hall' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Meet them yourself' })).toHaveCount(0)
  await context.close()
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

test('on staging a reveal can be replayed without touching the account', async ({ page }) => {
  test.slow() // the reveal takes about ten seconds
  const backend = await mockBackend(page, { heroes: heroesBody({ joined: ['lin-chong'] }) })
  await page.goto('/heroes?hero=lin-chong')
  await page.getByRole('link', { name: 'Replay reveal (staging)' }).click()
  await page.getByRole('button', { name: 'Reveal hero' }).click()
  await expect(page.getByRole('heading', { name: 'Lin Chong joins you' })).toBeVisible({ timeout: 20000 })
  await page.getByRole('button', { name: 'Replay again (staging)' }).click()
  await expect(page.getByRole('button', { name: 'Reveal hero' })).toBeVisible()
  expect(backend.api.some((c) => c.method === 'POST' && c.path === '/heroes')).toBe(false)
})

import { test, expect } from '@playwright/test'
import { mockBackend, signedIn, userActivity, heroesBody, daysAgo, USER } from './support/backend'

// Practice counts on the learner's own calendar day (Emily, 2026-12-29): the app
// says where they are, the backend works out the day (vocab: practice_service.py).
test.use({ timezoneId: 'Asia/Tokyo' })

test('the account learns a new time zone once, and each request says where we are', async ({ page }) => {
  await signedIn(page)
  const backend = await mockBackend(page, { user: { ...USER, time_zone: 'Europe/London' }, heroes: heroesBody({ joined: ['lin-chong'] }) })
  await page.goto('/profile')
  await expect(page.locator('.next')).toBeVisible()
  await expect.poll(() => backend.api.filter((c) => c.path === '/update_user').map((c) => c.body)).toEqual([{ time_zone: 'Asia/Tokyo' }])
  for (const path of ['/user_activity', '/progress', '/heroes']) {
    expect(backend.api.find((c) => c.path === path).query).toEqual({ tz: 'Asia/Tokyo' })
  }
})

test('nothing is sent when the account already has the time zone', async ({ page }) => {
  await signedIn(page)
  const backend = await mockBackend(page, { user: { ...USER, time_zone: 'Asia/Tokyo' } })
  await page.goto('/profile')
  await expect.poll(() => backend.api.some((c) => c.path === '/progress')).toBe(true)
  await page.waitForTimeout(500)
  expect(backend.api.filter((c) => c.path === '/update_user')).toHaveLength(0)
})

test('a new time zone is noticed when the app is reopened without reloading', async ({ page }) => {
  await signedIn(page)
  const backend = await mockBackend(page, { user: { ...USER, time_zone: 'Asia/Tokyo' } })
  const updates = () => backend.api.filter((c) => c.path === '/update_user').map((c) => c.body)
  const loads = () => backend.api.filter((c) => c.path === '/user').length
  await page.goto('/profile')
  await expect.poll(() => backend.api.some((c) => c.path === '/progress')).toBe(true)
  const loadsBefore = loads()
  expect(loadsBefore).toBeGreaterThan(0)

  // Chromium can't change a page's clock mid-test without a second override, so
  // the browser's answer is swapped: a flight while the app was in the background.
  const setVisibility = (state) => page.evaluate((s) => {
    Object.defineProperty(document, 'visibilityState', { value: s, configurable: true })
    document.dispatchEvent(new Event('visibilitychange'))
  }, state)
  await page.evaluate(() => {
    const real = Intl.DateTimeFormat.prototype.resolvedOptions
    Intl.DateTimeFormat.prototype.resolvedOptions = function () { return { ...real.call(this), timeZone: 'Europe/London' } }
  })
  await setVisibility('hidden')
  await page.waitForTimeout(200)
  expect(updates()).toEqual([])
  await setVisibility('visible')
  await expect.poll(updates).toEqual([{ time_zone: 'Europe/London' }])

  await setVisibility('hidden')
  await setVisibility('visible')
  await page.waitForTimeout(200)
  expect(updates()).toHaveLength(1)
  expect(loads()).toBe(loadsBefore)
})

test("the newest word is headed Today's words", async ({ page }) => {
  await signedIn(page)
  const record = userActivity()
  record.activity[daysAgo(0)].review_words = [] // the word for the date is late
  await mockBackend(page, { userActivity: record })
  for (const path of ['/write', '/sentences']) {
    await page.goto(path)
    await expect(page.getByRole('heading', { level: 2 }).first()).toHaveText("Today's words")
  }
})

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
  for (const path of ['/progress', '/heroes']) {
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

test("the newest word stays under Today's words until the next one arrives", async ({ page }) => {
  await signedIn(page)
  const record = userActivity()
  record.activity[daysAgo(0)].review_words = [] // after midnight UTC, before 20:00
  await mockBackend(page, { userActivity: record })
  for (const path of ['/write', '/sentences']) {
    await page.goto(path)
    await expect(page.getByRole('heading', { level: 2 }).first()).toHaveText("Today's words")
  }
})

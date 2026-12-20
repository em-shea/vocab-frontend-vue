import { test, expect } from '@playwright/test'
import { mockBackend, signedIn, QUIZ_REVIEW } from './support/backend'

// Screens that aren't tabs have a "Back" link (Emily, 2026-12-20): the
// installed app has no browser back button.

const back = (page) => page.getByRole('link', { name: 'Back', exact: true })

test('goes to the previous screen when there is one', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/leaderboard')
  await page.getByRole('link', { name: 'Credits' }).click()
  await expect(page).toHaveURL(/\/credits$/)
  await back(page).click()
  await expect(page).toHaveURL(/\/leaderboard$/)
})

test('opened straight from a link, signed out, it goes home', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/leaderboard')
  await back(page).click()
  await expect(page).toHaveURL(/\/$/)
})

test('opened straight from a link, signed in, it goes to the profile', async ({ page }) => {
  await signedIn(page)
  await mockBackend(page)
  await page.goto('/review')
  await back(page).click()
  await expect(page).toHaveURL(/\/profile$/)
})

test('the tab screens have no back link', async ({ page }) => {
  await mockBackend(page, { review: QUIZ_REVIEW })
  await page.goto('/quiz')
  await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible()
  await expect(back(page)).toHaveCount(0)
})

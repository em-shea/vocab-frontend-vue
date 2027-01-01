import { test, expect } from '@playwright/test'
import { mockBackend, signedIn } from './support/backend'

// Where the installed app opens (Emily, 2026-12-27): the profile when signed
// in, the home page otherwise. The website itself always opens to home.
async function inApp (page) {
  await page.addInitScript(() => {
    const mm = window.matchMedia.bind(window)
    window.matchMedia = (q) => q.includes('standalone')
      ? { matches: true, media: q, addEventListener () {}, removeEventListener () {}, addListener () {}, removeListener () {} }
      : mm(q)
  })
}
const at = (path) => (url) => url.pathname === path

test.beforeEach(async ({ page }) => { await mockBackend(page) })

test('signed in, the app opens to the profile', async ({ page }) => {
  await inApp(page)
  await signedIn(page)
  await page.goto('/')
  await expect(page).toHaveURL(at('/profile'))
  await expect(page.locator('.streak').first()).toBeVisible()
})

test('signed out, the app opens to the home page', async ({ page }) => {
  await inApp(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await expect(page).toHaveURL(at('/'))
})

test('signed in, the app still opens other links where they point', async ({ page }) => {
  await inApp(page)
  await signedIn(page)
  await page.goto('/leaderboard')
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await expect(page).toHaveURL(at('/leaderboard'))
})

test('signed in, the website in a browser still opens to home', async ({ page }) => {
  await signedIn(page)
  await page.goto('/')
  await expect(page.getByRole('link', { name: 'Go to your profile' })).toBeVisible()
  await expect(page).toHaveURL(at('/'))
})

test('About in the footer opens the home page, signed in and in the app', async ({ page }) => {
  await inApp(page)
  await signedIn(page)
  await page.goto('/profile')
  const about = page.locator('footer.site-footer').getByRole('link', { name: 'About' })
  await about.click()
  await expect(page).toHaveURL(at('/'))
  await expect(page.getByRole('heading', { name: 'Learn stroke order' })).toBeVisible()
  await expect(about).toHaveCount(0)
})

test('signing out in the app leads to the home page', async ({ page }) => {
  await inApp(page)
  await signedIn(page)
  await page.goto('/')
  await expect(page).toHaveURL(at('/profile'))
  await page.getByRole('link', { name: 'Settings' }).click()
  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page).toHaveURL(at('/'))
})

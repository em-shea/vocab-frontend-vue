import { test, expect } from '@playwright/test'
import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { mockBackend } from '../e2e/support/backend'

// The site as an installable app: manifest, icons, service worker, offline.

test('has a manifest an app can be installed from', async ({ page, request }) => {
  await page.goto('/')
  const href = await page.locator('link[rel="manifest"]').getAttribute('href')
  const manifest = await (await request.get(href)).json()
  expect(manifest).toMatchObject({ name: 'HHTT Staging', short_name: 'HHTT Staging', display: 'standalone', start_url: '/', theme_color: '#FAF5EA' })
  const sizes = manifest.icons.map((i) => i.sizes)
  expect(sizes).toEqual(expect.arrayContaining(['192x192', '512x512']))
  expect(manifest.icons.some((i) => i.purpose === 'maskable')).toBe(true)
  for (const icon of manifest.icons) expect((await request.get(icon.src)).ok(), icon.src).toBe(true)
  // This suite builds in staging mode, which uses the pale red icon set and its own name.
  for (const icon of manifest.icons) expect(icon.src).toMatch(/^\/icons\/pale-2\//)
  await expect(page).toHaveTitle('HHTT Staging')
  await expect(page.locator('meta[name="apple-mobile-web-app-title"]')).toHaveAttribute('content', 'HHTT Staging')
  const touch = page.locator('link[rel="apple-touch-icon"]')
  await expect(touch).toHaveAttribute('href', '/icons/pale-2/apple-touch-icon.png')
  await expect(page.locator('link[rel="icon"]')).toHaveAttribute('href', '/icons/pale-2/favicon-32.png')
  expect((await request.get(await touch.getAttribute('href'))).ok()).toBe(true)
  // Daily-word notifications use the same set.
  const pushSw = await (await request.get('/push-sw.js')).text()
  expect(pushSw).toContain("icon: '/icons/pale-2/icon-192.png'")
  expect(pushSw).not.toMatch(/'\/icons\/icon-/)
})

test('a service worker takes charge of the site', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/')
  const scope = await page.evaluate(async () => (await navigator.serviceWorker.ready).scope)
  expect(scope).toMatch(/^http:\/\/localhost:\d+\/$/)
})

test('offline, pages still open and say why words will not load', async ({ page, context }) => {
  await mockBackend(page)
  await page.goto('/')
  await page.evaluate(async () => { await navigator.serviceWorker.ready })
  // The first load installs the worker; reload so it controls the page.
  await page.reload()
  await expect.poll(() => page.evaluate(() => Boolean(navigator.serviceWorker.controller))).toBe(true)

  await context.setOffline(true)
  await page.goto('/review')
  await expect(page.getByRole('navigation').first()).toBeVisible()
  await expect(page.getByRole('status').filter({ hasText: "You're offline." })).toBeVisible()

  await context.setOffline(false)
  await expect(page.getByText("You're offline.")).toHaveCount(0)
})

test('API answers are never served from the cache', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/')
  await page.evaluate(async () => { await navigator.serviceWorker.ready })
  const cached = await page.evaluate(async () => {
    const urls = []
    for (const name of await caches.keys()) {
      const cache = await caches.open(name)
      for (const req of await cache.keys()) urls.push(req.url)
    }
    return urls
  })
  expect(cached.length).toBeGreaterThan(0)
  expect(cached.filter((u) => !u.startsWith(new URL(page.url()).origin))).toEqual([])
})

// A new version used to download and then wait until every window was closed,
// which an installed app on a phone may not do for days (Emily, 2026-12-26).
// It loads at the next change of screen, not under the reader's finger (2026-12-29).
test('an open app moves to a new version at the next screen', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/')
  await page.evaluate(async () => { await navigator.serviceWorker.ready })
  await page.reload()
  await page.evaluate(() => { window.oldVersion = true })

  const file = fileURLToPath(new URL('../../dist/sw.js', import.meta.url))
  const built = readFileSync(file, 'utf8')
  try {
    writeFileSync(file, `${built}\n// a new deploy`)
    await page.evaluate(async () => { await (await navigator.serviceWorker.getRegistration()).update() })
    // The new version takes over, and the page in use stays put.
    await page.evaluate(async () => {
      const reg = await navigator.serviceWorker.getRegistration()
      while (reg.installing || reg.waiting || reg.active.state !== 'activated') await new Promise((resolve) => setTimeout(resolve, 100))
    })
    await page.waitForTimeout(1500)
    expect(await page.evaluate(() => window.oldVersion === true)).toBe(true)
    await page.locator('footer.site-footer').getByRole('link', { name: 'Credits' }).click()
    await expect.poll(() => page.evaluate(() => window.oldVersion === true).catch(() => true), { timeout: 15000 }).toBe(false)
    await expect(page).toHaveURL(/\/credits/)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    const waiting = await page.evaluate(async () => Boolean((await navigator.serviceWorker.getRegistration()).waiting))
    expect(waiting).toBe(false)
  } finally {
    writeFileSync(file, built)
  }
})

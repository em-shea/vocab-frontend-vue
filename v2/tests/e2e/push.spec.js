import { test, expect } from '@playwright/test'
import { mockBackend, signedIn } from './support/backend'

// Daily word notifications in profile settings. The dev server runs without a
// service worker, so the browser's push pieces are stood in for here.
async function fakePush (page, { permission = 'default', answer = 'granted', subscribed = false } = {}) {
  await page.addInitScript(({ permission, answer, subscribed }) => {
    let sub = subscribed ? { endpoint: 'https://push.example.com/me' } : null
    const make = () => ({
      endpoint: 'https://push.example.com/me',
      toJSON: () => ({ endpoint: 'https://push.example.com/me', keys: { p256dh: 'k', auth: 'a' } }),
      unsubscribe: async () => { sub = null; return true }
    })
    if (sub) sub = make()
    const pushManager = {
      getSubscription: async () => sub,
      subscribe: async () => { sub = make(); return sub }
    }
    Object.defineProperty(navigator, 'serviceWorker', { value: { ready: Promise.resolve({ pushManager }) } })
    window.PushManager = window.PushManager || function () {}
    window.Notification = { permission, requestPermission: async () => { window.Notification.permission = answer; return answer } }
  }, { permission, answer, subscribed })
}

async function pushCalls (page) {
  const calls = []
  await page.route('**/push', async (route) => {
    calls.push(route.request().postDataJSON())
    await route.fulfill({ status: 200, contentType: 'application/json', body: '{"message":"ok"}' })
  })
  return calls
}

test.beforeEach(async ({ page }) => {
  await mockBackend(page)
  await signedIn(page)
})

test('turning notifications on and off saves this device', async ({ page }) => {
  await fakePush(page)
  const calls = await pushCalls(page)
  await page.goto('/settings')

  const toggle = page.getByRole('switch', { name: 'Push notifications on this device' })
  await expect(toggle).not.toBeChecked()
  await toggle.click()
  await expect(toggle).toBeChecked()
  await expect.poll(() => calls.length).toBe(1)
  expect(calls[0]).toMatchObject({ action: 'subscribe', subscription: { endpoint: 'https://push.example.com/me' } })

  await toggle.click()
  await expect(toggle).not.toBeChecked()
  await expect.poll(() => calls.length).toBe(2)
  expect(calls[1]).toEqual({ action: 'unsubscribe', subscription: { endpoint: 'https://push.example.com/me' } })
})

test('a device already subscribed shows the toggle on', async ({ page }) => {
  await fakePush(page, { permission: 'granted', subscribed: true })
  await page.goto('/settings')
  await expect(page.getByRole('switch', { name: 'Push notifications on this device' })).toBeChecked()
})

test('saying no to the browser leaves it off and explains how to allow', async ({ page }) => {
  await fakePush(page, { answer: 'denied' })
  const calls = await pushCalls(page)
  await page.goto('/settings')
  await page.getByRole('switch', { name: 'Push notifications on this device' }).click()
  await expect(page.getByText('Notifications are blocked for this site.')).toBeVisible()
  expect(calls).toHaveLength(0)
})

test('a failed save says so and leaves the toggle off', async ({ page }) => {
  await fakePush(page)
  await page.route('**/push', (route) => route.fulfill({ status: 502, body: '{}' }))
  await page.goto('/settings')
  const toggle = page.getByRole('switch', { name: 'Push notifications on this device' })
  await toggle.click()
  await expect(page.locator('#daily-words').getByRole('alert')).toHaveText("Couldn't change notifications. Please try again.")
  await expect(toggle).not.toBeChecked()
})

// Grayed out with how to get it, where it can't be turned on here (Emily, 2027-01-01).
const without = (page, ua) => page.addInitScript((ua) => {
  delete window.PushManager
  if (ua) Object.defineProperty(navigator, 'userAgent', { value: ua })
}, ua)
const inAppSwitch = (page) => page.getByRole('switch', { name: 'Push notifications in the app' })

test('on an iPhone in the browser, the switch is off limits and says to install the app', async ({ page }) => {
  await without(page, 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')
  await page.goto('/settings')
  await expect(inAppSwitch(page)).toBeDisabled()
  await expect(page.getByText('install the app: tap Share, then Add to Home Screen')).toBeVisible()
})

test('on a browser with no notifications, it points to the phone', async ({ page }) => {
  await without(page)
  await page.goto('/settings')
  await expect(inAppSwitch(page)).toBeDisabled()
  await expect(page.getByText('open haohaotiantian.com on your phone and install the app')).toBeVisible()
})

// The red card on Profile (Emily, 2026-12-11): only in the installed app, only
// after a practice saved there, and Turn on swaps the daily email for push.
async function inApp (page, { practiced }) {
  await page.addInitScript((practiced) => {
    const mm = window.matchMedia.bind(window)
    window.matchMedia = (q) => q.includes('standalone')
      ? { matches: true, media: q, addEventListener () {}, removeEventListener () {}, addListener () {}, removeListener () {} }
      : mm(q)
    if (practiced) localStorage.setItem('hhtt.appActivity', '1')
  }, practiced)
}

test('the notifications card waits for a practice in the app', async ({ page }) => {
  await fakePush(page)
  await inApp(page, { practiced: false })
  await page.goto('/profile')
  await expect(page.getByRole('heading', { name: 'Streak' }).or(page.locator('.streak')).first()).toBeVisible()
  await expect(page.getByRole('heading', { name: "Get today's word as a notification" })).toHaveCount(0)
})

test('Turn on saves this device and stops the daily email', async ({ page }) => {
  await fakePush(page)
  await inApp(page, { practiced: true })
  const calls = await pushCalls(page)
  const updates = []
  await page.route('**/update_user', async (route) => {
    updates.push(route.request().postDataJSON())
    await route.fulfill({ status: 200, contentType: 'application/json', body: '{}' })
  })
  await page.goto('/profile')
  await page.getByRole('button', { name: 'Turn on' }).click()
  await expect(page.getByRole('heading', { name: "Get today's word as a notification" })).toHaveCount(0)
  expect(calls.map((c) => c.action)).toEqual(['subscribe'])
  expect(updates).toEqual([{ daily_email: false }])
})

test('the daily email switch in settings saves on and off', async ({ page }) => {
  const updates = []
  await page.route('**/update_user', async (route) => {
    updates.push(route.request().postDataJSON())
    await route.fulfill({ status: 200, contentType: 'application/json', body: '{}' })
  })
  await page.goto('/settings')
  const daily = page.getByRole('switch', { name: 'Email', exact: true })
  await expect(daily).toBeChecked()
  await daily.click()
  await expect(daily).not.toBeChecked()
  expect(updates).toEqual([{ daily_email: false }])
})

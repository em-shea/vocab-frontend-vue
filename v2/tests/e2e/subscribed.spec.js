import { test, expect } from '@playwright/test'
import { mockBackend, watchForErrors, HSK1 } from './support/backend'

// After subscribing on the home page: the old site emailed a sign-in link and
// went to /subscribed, which says to look for it. This keeps both.

test('subscribing emails a sign-in link and leads to the confirmation', async ({ page }) => {
  const backend = await mockBackend(page)
  const problems = watchForErrors(page)
  await page.goto('/')

  const form = page.locator('form').first()
  await expect(form.getByRole('combobox')).toHaveValue(HSK1)
  await form.getByRole('textbox').fill('new@example.com')
  await form.getByRole('button').click()

  await expect(page).toHaveURL(/\/subscribed/)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Confirm your email')
  await expect(page.getByText('We have emailed a sign-in link and a 6-digit code to new@example.com.')).toBeVisible()
  await expect(page.getByText('The link and code expire after 10 minutes.')).toBeVisible()
  // Sign-up, then the sign-in link, in that order.
  expect(backend.cognito).toEqual(['SignUp', 'InitiateAuth'])
  await page.getByRole('link', { name: 'Get a new link' }).click()
  await expect(page).toHaveURL(/\/signin/)
  expect(problems).toEqual([])
})

test('if the sign-in link cannot be sent, the subscription still counts', async ({ page }) => {
  const backend = await mockBackend(page, { knownUser: false })
  await page.goto('/')
  const form = page.locator('form').first()
  await form.getByRole('textbox').fill('new@example.com')
  await form.getByRole('button').click()

  await expect(page).toHaveURL(/\/subscribed/)
  await expect(page.getByText('We have emailed you a sign-in link.')).toBeVisible()
  expect(backend.api.some((c) => c.path === '/set_subs')).toBe(true)
})

test('in Chinese, the confirmation keeps the language', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/?lang=cn')
  const form = page.locator('form').first()
  await form.getByRole('textbox').fill('new@example.com')
  await form.getByRole('button').click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('确认你的邮箱')
  await expect(page).toHaveURL(/\/subscribed\?lang=cn/)
})

// The installed iPhone app never sees the emailed link, so a new subscriber
// signs in there by typing the code, right here.
test('a new subscriber signs in by typing the emailed code', async ({ page }) => {
  const backend = await mockBackend(page, { validCode: '482913' })
  const problems = watchForErrors(page)
  await page.goto('/')
  const form = page.locator('form').first()
  await form.getByRole('textbox').fill('new@example.com')
  await form.getByRole('button').click()
  await expect(page).toHaveURL(/\/subscribed/)

  await page.getByLabel('6-digit code').fill('111111')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await expect(page.getByText('That code is not right.')).toBeVisible()

  await page.getByLabel('6-digit code').fill('482913')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await expect(page).toHaveURL((url) => url.pathname === '/profile')
  expect(backend.cognito).toEqual(['SignUp', 'InitiateAuth', 'RespondToAuthChallenge', 'RespondToAuthChallenge'])
  expect(problems).toEqual([])
})

test('subscribing from the sign-in page also offers the code box', async ({ page }) => {
  await mockBackend(page, { validCode: '482913' })
  await page.goto('/signin?next=%2Fquiz')
  await page.getByRole('button', { name: 'Create account' }).click()
  await page.getByLabel('Email address').fill('new@example.com')
  await page.getByRole('button', { name: 'Subscribe' }).click()
  await expect(page).toHaveURL(/\/subscribed/)
  await page.getByLabel('6-digit code').fill('482913')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await expect(page).toHaveURL((url) => url.pathname === '/quiz')
})

test('an old link to /subscribed still opens', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/subscribed')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Confirm your email')
  await expect(page.getByText('We have emailed you a sign-in link.')).toBeVisible()
  // Nothing was asked for from this browser, so there is no code to type.
  await expect(page.getByLabel('6-digit code')).toHaveCount(0)
})

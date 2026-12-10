import { test, expect } from '@playwright/test'
import { mockBackend, signedIn, watchForErrors, EMAIL } from './support/backend'

// Signing in, start to finish, as a subscriber experiences it: ask for a link,
// get told to check email, open the link, arrive signed in.

test('a subscriber signs in with the emailed link', async ({ page }) => {
  const backend = await mockBackend(page)
  const problems = watchForErrors(page)

  await page.goto('/')
  await page.getByRole('link', { name: 'Sign in' }).click()
  await expect(page).toHaveURL(/\/signin/)

  await page.getByLabel('Email address').fill(EMAIL)
  await page.getByRole('button', { name: 'Send sign-in link' }).click()

  await expect(page).toHaveURL(/\/verification/)
  await expect(page.getByRole('heading', { name: 'Sign-in link sent' })).toBeVisible()
  await expect(page.getByText(EMAIL)).toBeVisible()
  expect(backend.cognito).toEqual(['InitiateAuth'])

  // The email link is a fresh page load, as it is from a mail client.
  await page.goto('/verification?code=good-code')

  // From the home page, sign-in leads to the profile, as it always has.
  await expect(page).toHaveURL((url) => url.pathname === '/profile')
  await expect(page.locator('header.nav').getByRole('link', { name: 'Profile', exact: true })).toHaveAttribute('href', '/profile')

  // The API authorizer wants the raw token. "Bearer …" is rejected with a 401,
  // which would sign everyone out of everything, so pin it here.
  const userCall = backend.api.find((c) => c.path === '/user')
  expect(userCall.headers.authorization).toMatch(/^eyJ/)
  expect(backend.api.some((c) => c.method === 'POST' && c.path === '/update_login')).toBe(true)
  expect(problems).toEqual([])
})

test('signing in brings you back to the page you were on', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/review?list_id=1ebcad3f-5dfd-6bfe-bda4-acde48001122')
  await page.getByRole('navigation').getByRole('link', { name: 'Sign in' }).click()
  await expect(page).toHaveURL(/\/signin\?next=/)

  await page.getByLabel('Email address').fill(EMAIL)
  await page.getByRole('button', { name: 'Send sign-in link' }).click()
  await expect(page).toHaveURL(/\/verification/)

  // The emailed link carries no return address; this browser remembers it.
  await page.goto('/verification?code=good-code')
  await expect(page).toHaveURL((url) => url.pathname === '/review' && url.searchParams.get('list_id') === '1ebcad3f-5dfd-6bfe-bda4-acde48001122')
  await expect(page.locator('header.nav').getByRole('link', { name: 'Profile', exact: true })).toBeVisible()
})

test('signed-out visitors sent to sign in from a signed-in page come back to it', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/profile-settings')
  await expect(page).toHaveURL((url) => url.pathname === "/signin" && url.searchParams.get("next") === "/profile-settings")
  await page.getByLabel('Email address').fill(EMAIL)
  await page.getByRole('button', { name: 'Send sign-in link' }).click()
  // Wait for the link to be asked for before opening it.
  await expect(page).toHaveURL(/\/verification/)
  await page.goto('/verification?code=good-code')
  await expect(page).toHaveURL((url) => url.pathname === '/profile-settings')
})

test('a return address that leads off the site is ignored', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/signin?next=' + encodeURIComponent('//evil.example/steal'))
  await page.getByLabel('Email address').fill(EMAIL)
  await page.getByRole('button', { name: 'Send sign-in link' }).click()
  // Wait for the link to be asked for before opening it.
  await expect(page).toHaveURL(/\/verification/)
  await page.goto('/verification?code=good-code')
  await expect(page).toHaveURL((url) => url.pathname === '/profile' && url.host.startsWith('localhost'))
})

test('the sign-in survives a reload', async ({ page }) => {
  await mockBackend(page)
  await signedIn(page)
  await page.goto('/')
  await expect(page.locator('header.nav').getByRole('link', { name: 'Profile', exact: true })).toBeVisible()
  await page.reload()
  await expect(page.locator('header.nav').getByRole('link', { name: 'Profile', exact: true })).toBeVisible()
})

test('an address that is not an email is caught before anything is sent', async ({ page }) => {
  const backend = await mockBackend(page)
  await page.goto('/signin')
  await page.getByLabel('Email address').fill('not-an-email')
  await page.getByRole('button', { name: 'Send sign-in link' }).click()

  await expect(page.getByRole('alert')).toHaveText('Please enter a valid email address.')
  await expect(page).toHaveURL(/\/signin/)
  expect(backend.cognito).toEqual([])
})

test('an address with no account is offered a new one, with the address filled in', async ({ page }) => {
  const backend = await mockBackend(page, { knownUser: false })
  await page.goto('/signin?next=%2Fquiz')
  await page.locator('#signin-email').fill('stranger@example.com')
  await page.getByRole('button', { name: 'Send sign-in link' }).click()

  await expect(page.getByRole('alert')).toContainText('could not find an account')
  await expect(page.getByText('Choose a level to create one.')).toBeVisible()
  await expect(page).toHaveURL(/\/signin/)
  // The address is not asked for twice.
  await expect(page.getByLabel('Email address')).toHaveCount(1)

  await page.getByRole('button', { name: 'Subscribe' }).click()
  await expect(page).toHaveURL(/\/subscribed/)
  expect(backend.cognito).toContain('SignUp')
  // The sign-in link the new account is sent still returns to where they started.
  expect(await page.evaluate(() => localStorage.getItem('hhtt.afterSignIn'))).toBe('/quiz')
})

test('a new visitor creates an account from the sign-in page', async ({ page }) => {
  const backend = await mockBackend(page)
  const problems = watchForErrors(page)
  await page.goto('/signin?next=%2Fquiz')
  // What they typed so far comes along.
  await page.getByLabel('Email address').fill('new@example.com')
  await page.getByRole('button', { name: 'Create account' }).click()

  await expect(page.getByRole('heading', { name: 'Create an account' })).toBeVisible()
  await expect(page).toHaveURL(/\/signin/)
  await expect(page.getByLabel('Email address')).toHaveValue('new@example.com')
  await expect(page.getByLabel('Choose an HSK Level')).toBeVisible()

  await page.getByRole('button', { name: 'Subscribe' }).click()
  await expect(page).toHaveURL(/\/subscribed/)
  expect(backend.cognito).toContain('SignUp')
  // The sign-in link the new account is sent still returns to where they started.
  expect(await page.evaluate(() => localStorage.getItem('hhtt.afterSignIn'))).toBe('/quiz')
  expect(problems).toEqual([])
})

test('the create-account form can switch back to signing in', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/signin')
  await page.getByRole('button', { name: 'Create account' }).click()
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Send sign-in link' })).toBeVisible()
})

test('creating an account works in Chinese', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/signin?lang=cn')
  await page.getByRole('button', { name: '创建账号' }).click()
  await expect(page.getByRole('heading', { name: '创建账号' })).toBeVisible()
})

test('links from emails arrive with the address filled in', async ({ page }) => {
  await mockBackend(page)
  await page.goto(`/signin?email=${encodeURIComponent(EMAIL)}`)
  await expect(page.getByLabel('Email address')).toHaveValue(EMAIL)
})

test('an expired or wrong link says so and offers a new one', async ({ page }) => {
  const backend = await mockBackend(page)
  await page.goto('/signin')
  await page.getByLabel('Email address').fill(EMAIL)
  await page.getByRole('button', { name: 'Send sign-in link' }).click()
  await expect(page).toHaveURL(/\/verification/)

  await page.goto('/verification?code=stale-code')
  await expect(page.getByText('That link is incorrect or has expired.')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Sign in' })).toBeVisible() // still signed out

  await page.getByRole('button', { name: 'Resend sign-in link' }).click()
  await expect(page.getByText('Link resent. Please check your email.')).toBeVisible()
  expect(backend.cognito).toEqual(['InitiateAuth', 'RespondToAuthChallenge', 'InitiateAuth'])
})

test('a link opened in a different browser explains why it cannot work', async ({ page }) => {
  const backend = await mockBackend(page)
  await page.goto('/verification?code=good-code')

  await expect(page.getByRole('heading', { name: 'Type the code instead' })).toBeVisible()
  await expect(page.getByText('type the 6-digit code from the email')).toBeVisible()
  expect(backend.cognito).toEqual([])
  await page.getByRole('link', { name: 'Start again' }).click()
  await expect(page).toHaveURL(/\/signin/)
})

// The app installed on an iPhone's Home Screen never sees the emailed link:
// links open in Safari or the mail app, which keep separate storage. So the
// email carries a 6-digit code, typed where the sign-in was asked for.
test('a subscriber signs in by typing the emailed code', async ({ page }) => {
  const backend = await mockBackend(page, { validCode: '482913' })
  const problems = watchForErrors(page)
  await page.goto('/signin')
  await page.getByLabel('Email address').fill(EMAIL)
  await page.getByRole('button', { name: 'Send sign-in link' }).click()
  await expect(page).toHaveURL(/\/verification/)

  // Pasted from an email, it may come with spaces.
  await page.getByLabel('6-digit code').fill(' 482 913 ')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()

  await expect(page).toHaveURL((url) => url.pathname === '/profile')
  expect(backend.cognito).toEqual(['InitiateAuth', 'RespondToAuthChallenge'])
  expect(problems).toEqual([])
})

test('a mistyped code can be tried again, until the tries run out', async ({ page }) => {
  await mockBackend(page, { validCode: '482913' })
  await page.goto('/signin')
  await page.getByLabel('Email address').fill(EMAIL)
  await page.getByRole('button', { name: 'Send sign-in link' }).click()
  await expect(page).toHaveURL(/\/verification/)

  const box = page.getByLabel('6-digit code')
  const signIn = page.getByRole('button', { name: 'Sign in', exact: true })

  // Too short is caught here, without spending a try.
  await box.fill('4829')
  await signIn.click()
  await expect(page.getByText('That code is not right.')).toBeVisible()

  await box.fill('111111')
  await signIn.click()
  await expect(page.getByText('That code is not right.')).toBeVisible()
  await expect(box).toHaveValue('')

  await box.fill('222222')
  await signIn.click()
  await expect(page.getByText('That code is not right.')).toBeVisible()

  await box.fill('333333')
  await signIn.click()
  await expect(page.getByText('That code has expired or had too many tries.')).toBeVisible()
  await expect(page).toHaveURL(/\/verification/)
})

test('a mistyped code does not stop the right one working', async ({ page }) => {
  await mockBackend(page, { validCode: '482913' })
  await page.goto('/signin')
  await page.getByLabel('Email address').fill(EMAIL)
  await page.getByRole('button', { name: 'Send sign-in link' }).click()

  await page.getByLabel('6-digit code').fill('111111')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await expect(page.getByText('That code is not right.')).toBeVisible()

  await page.getByLabel('6-digit code').fill('482913')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await expect(page).toHaveURL((url) => url.pathname === '/profile')
})

test('the check-your-email page sends a visitor with nothing pending to sign in', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/verification')
  await expect(page).toHaveURL(/\/signin/)
})

test('signing in works in Chinese', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/signin?lang=cn')
  await page.getByLabel('电子邮箱').fill(EMAIL)
  await page.getByRole('button', { name: '发送登录链接' }).click()
  await expect(page.getByRole('heading', { name: '登录链接已发送' })).toBeVisible()
  await expect(page).toHaveURL(/lang=cn/)
})

import { test, expect } from '@playwright/test'
import {
  mockBackend, signedIn, watchForErrors, userActivity, profileQuiz, daysAgo, EMAIL, USER, HSK1, HSK2, heroesBody
} from './support/backend'

// The signed-in learner's own pages: the profile, where sign-in lands, and
// its settings. Both are for signed-in visitors only.

test.describe('profile', () => {
  test('shows who is signed in, today\'s words and recent quizzes', async ({ page }) => {
    await signedIn(page)
    const backend = await mockBackend(page, {
      userActivity: userActivity({
        subscriptions: [...USER.subscriptions, { list_id: HSK2, list_name: 'HSK Level 2', character_set: 'traditional', status: 'subscribed' }]
      }),
      quizzes: [
        profileQuiz('q1', daysAgo(3), 6, 10, HSK2),
        profileQuiz('q2', daysAgo(1), 9, 10)
      ]
    })
    const problems = watchForErrors(page)
    await page.goto('/profile')

    // The name, read with its pinyin. No profile picture for now.
    const heading = page.getByRole('heading', { level: 1 })
    await expect(heading).toContainText('小')
    await expect(heading).toContainText('安')
    // No pinyin on the profile; it is on the settings page (Emily, 2026-11-23).
    await expect(heading.locator('rt')).toHaveCount(0)
    await expect(page.getByText('xiǎo')).toHaveCount(0)
    await expect(page.locator('.head__seal')).toHaveCount(0)
    // When they started; the email is only on the settings page (Emily, 2026-11-22).
    await expect(page.getByText('Studying since June 2021')).toBeVisible()
    await expect(page.getByRole('main').getByText(EMAIL)).toHaveCount(0)

    // The newest word from each list, inviting a quiz and a sentence (no review).
    await expect(page.getByRole('heading', { name: 'Today\'s words' })).toBeVisible()
    const cards = page.getByRole('article')
    await expect(cards).toHaveCount(2)
    await expect(cards.nth(0)).toContainText('爱护')
    await expect(cards.nth(0)).toContainText('HSK Level 1')
    await expect(cards.nth(1)).toContainText('幫助') // HSK 2 is taken in traditional
    // Not done yet: each task is a button (Emily, 2026-11-22).
    await expect(cards.nth(0).getByRole('link', { name: /^Take the HSK Level 1( 简)? quiz$/ }))
      .toHaveAttribute('href', `/quiz?list_id=${HSK1}`)
    await expect(cards.nth(0).getByRole('link', { name: 'Write a sentence' })).toHaveAttribute('href', `/sentences?list_id=${HSK1}`)
    await expect(cards.nth(0).locator('.taskbox')).toHaveCount(0)
    await expect(cards.nth(0).getByRole('link', { name: 'Review' })).toHaveCount(0)
    // Yesterday's quiz doesn't count for today's word.
    await expect(cards.nth(0).getByText('done', { exact: true })).toHaveCount(0)
    // No Quizzes, Sentences or Stroke order boxes (Emily, 2026-11-30).
    for (const name of ['Quizzes', 'Sentences', 'Stroke order']) {
      await expect(page.getByRole('heading', { name, exact: true })).toHaveCount(0)
    }

    for (const path of ['/user_activity', '/quizzes']) {
      const call = backend.api.find((c) => c.path === path)
      expect(call, `${path} was not called`).toBeTruthy()
      expect(call.method).toBe('GET')
      expect(call.headers.authorization).toMatch(/^eyJ/)
    }
    expect(problems).toEqual([])
    expect(backend.unexpected).toEqual([])
  })

  test('the daily notification link, /profile#today, opens at today\'s words', async ({ page }) => {
    // A phone, so the name card and streak push today's words below the fold.
    await page.setViewportSize({ width: 390, height: 600 })
    await signedIn(page)
    await mockBackend(page, { userActivity: userActivity(), quizzes: [] })
    await page.goto('/profile#today')

    await expect(page.getByRole('heading', { name: /^Today's words?$/ })).toBeVisible()
    // Scrolled so the section sits just under the sticky nav, not at the page top.
    await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(0)
    const top = await page.locator('#today').evaluate((el) => el.getBoundingClientRect().top)
    expect(top).toBeGreaterThanOrEqual(0)
    expect(top).toBeLessThan(150)
  })

  test('a quiz taken today ticks off its word', async ({ page }) => {
    await signedIn(page)
    await mockBackend(page, { userActivity: userActivity(), quizzes: [profileQuiz('q-today', daysAgo(0), 8, 10)] })
    await page.goto('/profile')
    const card = page.getByRole('article').first()
    await expect(card.getByText('done', { exact: true })).toHaveCount(1)
    await expect(card.locator('.taskbox--done')).toHaveCount(1)
    await expect(card.getByRole('link', { name: /^Take the .* quiz$/ })).toHaveCount(0)
  })

  test('each word card follows its list\'s character set, and names say which', async ({ page }) => {
    await signedIn(page)
    const ua = userActivity({ subscriptions: [...USER.subscriptions, { list_id: HSK2, list_name: 'HSK Level 2', character_set: 'traditional', status: 'subscribed' }] })
    await mockBackend(page, { userActivity: ua })
    await page.goto('/profile?char=simplified')
    const cards = page.getByRole('article')
    await expect(cards.nth(0)).toContainText('HSK LEVEL 1 简', { ignoreCase: true })
    await expect(cards.nth(1)).toContainText('HSK LEVEL 2 繁', { ignoreCase: true })
    await expect(cards.nth(1).locator('.hanzi').first()).toHaveText('幫助')
    await expect(cards.nth(0).locator('.hanzi').first()).toHaveText('爱护')
  })

  test('stroke order practised today ticks off its word', async ({ page }) => {
    await signedIn(page)
    const ua = userActivity()
    const days = Object.keys(ua.activity).sort()
    ua.activity[days.at(-1)].review_words[0].written = true
    if (days.length > 1) ua.activity[days.at(-2)].review_words.forEach((e) => { e.written = true })
    await mockBackend(page, { userActivity: ua })
    await page.goto('/profile')
    const card = page.getByRole('article').first()
    await expect(card.locator('.taskbox--done')).toHaveCount(1)
  })

  test('with no name set, a plain heading stands in (not the email) and a name can be chosen', async ({ page }) => {
    await signedIn(page)
    await mockBackend(page, { userActivity: userActivity({ alias: 'Not set', aliasPinyin: 'Not set' }) })
    await page.goto('/profile')
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Your profile')
    await expect(page.getByRole('main').getByText(EMAIL)).toHaveCount(0)
    await expect(page.locator('.head__seal')).toHaveCount(0)
    await page.getByRole('link', { name: 'Choose a profile name' }).click()
    await expect(page).toHaveURL(/\/settings/)
  })

  test('with no lists, says so and points to managing them', async ({ page }) => {
    await signedIn(page)
    await mockBackend(page, { userActivity: userActivity({ subscriptions: [] }) })
    await page.goto('/profile')
    await expect(page.getByRole('heading', { name: 'Today\'s word' })).toBeVisible()
    await expect(page.getByText('You are not subscribed to any lists.')).toBeVisible()
    await expect(page.getByRole('article')).toHaveCount(0)
    await expect(page.getByRole('main').getByRole('link', { name: 'Manage lists' }).last()).toHaveAttribute('href', '/settings#lists')
  })

  test('a failed load says so and can be retried', async ({ page }) => {
    await signedIn(page)
    const backend = await mockBackend(page, { userActivityFails: true })
    await page.goto('/profile')
    await expect(page.getByRole('alert')).toContainText('We could not load your profile.')
    backend.userActivityFails = false
    await page.getByRole('button', { name: 'Try again' }).click()
    await expect(page.getByRole('heading', { level: 1 })).toContainText('安')
  })

  test('if only the quiz history fails, the rest still shows', async ({ page }) => {
    await signedIn(page)
    await mockBackend(page, { quizzesFails: true, quizzes: [profileQuiz('q1', daysAgo(2), 5, 5)] })
    await page.goto('/profile')
    await expect(page.getByRole('article')).toHaveCount(1)
    await expect(page.getByRole('alert')).toHaveCount(0)
  })

  test('signed out, it sends the visitor to sign in without asking the API', async ({ page }) => {
    const backend = await mockBackend(page)
    await page.goto('/profile')
    await expect(page).toHaveURL(/\/signin/)
    expect(backend.api.some((c) => c.path === '/user_activity')).toBe(false)
  })

  test('the nav leads to the profile once signed in', async ({ page }) => {
    await mockBackend(page)
    await page.goto('/')
    await expect(page.getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', '/signin')

    await signedIn(page)
    await page.goto('/review')
    await page.locator('header.nav').getByRole('link', { name: 'Profile', exact: true }).click()
    await expect(page).toHaveURL(/\/profile$/)
  })

  test('signing out goes home and the nav offers sign-in again', async ({ page }) => {
    await signedIn(page)
    await mockBackend(page)
    await page.goto('/profile')
    // The profile holds no account links: the cog leads to all of it.
    await expect(page.getByRole('button', { name: 'Sign out' })).toHaveCount(0)
    await page.getByRole('link', { name: 'Settings' }).click()
    await page.getByRole('button', { name: 'Sign out' }).click()
    await expect(page).toHaveURL((url) => url.pathname === '/')
    await expect(page.getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', '/signin')
    // The session is gone, not just hidden: the profile now asks for sign-in.
    // (addInitScript re-seeds the session on every load, so check storage now.)
    expect(await page.evaluate(() => Object.keys(localStorage).some((k) => k.endsWith('.idToken')))).toBe(false)
  })

  test('the old /my-quizzes link opens the profile, keeping its parameters', async ({ page }) => {
    await signedIn(page)
    await mockBackend(page, { quizzes: [profileQuiz('q1', daysAgo(1), 7, 10)] })
    await page.goto('/my-quizzes?char=traditional')
    await expect(page).toHaveURL((url) => url.pathname === '/profile' && url.searchParams.get('char') === 'traditional')
    await expect(page.getByRole('heading', { name: /^Today's words?$/ })).toBeVisible()
  })
})

test.describe('settings', () => {
  test('names show their pinyin here, except in 中文 mode', async ({ page }) => {
    await signedIn(page)
    await mockBackend(page, { user: { ...USER, user_alias: '小安', user_alias_pinyin: 'xiǎo ān', 'Language preference': undefined } })
    await page.goto('/settings')
    await expect(page.getByLabel('Profile name').locator('option', { hasText: '小安' })).toHaveText(/小安 xiǎo ān/)
  })

  test('choosing a name saves it at once, in the shape the API stores', async ({ page }) => {
    await signedIn(page)
    const backend = await mockBackend(page, { user: { ...USER, user_alias: '小安', user_alias_pinyin: 'xiǎo ān' } })
    const problems = watchForErrors(page)
    await page.goto('/settings')

    await expect(page.getByRole('heading', { name: 'Settings', level: 1 })).toBeVisible()
    await expect(page.getByRole('main').getByText(EMAIL)).toBeVisible() // settings keeps the email
    const select = page.getByLabel('Profile name')
    await expect(select).toHaveValue('小安')

    await select.selectOption('小陈')
    await expect(page.locator('#settings-save')).toHaveText('Saved.')
    const call = backend.api.find((c) => c.method === 'POST' && c.path === '/update_user')
    expect(call.headers.authorization).toMatch(/^eyJ/)
    // Only the name: the stored emoji and preferences are left alone.
    expect(call.body).toEqual({ user_alias: '小陈', user_alias_pinyin: 'xiǎo chén' })
    expect(problems).toEqual([])
  })

  test('"No name" clears it the way the old screen did', async ({ page }) => {
    await signedIn(page)
    const backend = await mockBackend(page, { user: { ...USER, user_alias: '小安', user_alias_pinyin: 'xiǎo ān' } })
    await page.goto('/settings')
    await page.getByLabel('Profile name').selectOption({ label: 'No name' })
    await expect(page.locator('#settings-save')).toHaveText('Saved.')
    expect(backend.api.find((c) => c.path === '/update_user').body).toEqual({ user_alias: 'Not set', user_alias_pinyin: 'Not set' })
  })

  test('a name not on the list is kept rather than shown blank', async ({ page }) => {
    await signedIn(page)
    await mockBackend(page, { user: { ...USER, user_alias: '宋江', user_alias_pinyin: 'sòng jiāng' } })
    await page.goto('/settings')
    await expect(page.getByLabel('Profile name')).toHaveValue('宋江')
  })

  test('a failed save says so and can be retried', async ({ page }) => {
    await signedIn(page)
    const backend = await mockBackend(page, { updateUserFails: true })
    await page.goto('/settings')
    await expect(page.getByLabel('Profile name')).toHaveValue('Not set')
    await page.getByLabel('Profile name').selectOption('小安')
    await expect(page.locator('#settings-save')).toHaveText('We could not save your profile name.')
    backend.updateUserFails = false
    await page.getByRole('button', { name: 'Try again' }).click()
    await expect(page.locator('#settings-save')).toHaveText('Saved.')
    expect(backend.api.filter((c) => c.path === '/update_user').map((c) => c.body.user_alias)).toEqual(['小安', '小安'])
  })

  test('a failed load says so and can be retried', async ({ page }) => {
    await signedIn(page)
    const backend = await mockBackend(page, { userFails: true })
    await page.goto('/settings')
    await expect(page.getByRole('alert')).toContainText('We could not load your profile.')
    backend.userFails = false
    await page.getByRole('button', { name: 'Try again' }).click()
    await expect(page.getByLabel('Profile name')).toBeVisible()
  })

  test('signed out, it sends the visitor to sign in', async ({ page }) => {
    const backend = await mockBackend(page)
    await page.goto('/settings')
    await expect(page).toHaveURL(/\/signin/)
    expect(backend.api.some((c) => c.method === 'POST')).toBe(false)
  })

  // Emails link to both old addresses, one to a section.
  test('the old addresses lead to the page, at the right section', async ({ page }) => {
    await signedIn(page)
    await mockBackend(page)
    for (const [from, to, section] of [['/profile-settings', '/settings', null], ['/profile-settings#news', '/settings#news', '#news'], ['/manage-lists', '/settings#lists', '#lists']]) {
      await page.goto('/')
      await page.goto(from)
      await expect(page).toHaveURL((url) => url.pathname + url.hash === to)
      if (section) await expect(page.locator(section)).toBeInViewport()
    }
  })

  test('language and characters are on the page, and saved to the account', async ({ page }) => {
    await signedIn(page)
    const backend = await mockBackend(page)
    await page.goto('/settings')
    await expect(page.getByLabel('Profile name')).toBeVisible()
    await page.getByRole('button', { name: /^Traditional \(/ }).click()
    await expect(page.getByRole('button', { name: /^Traditional \(/ })).toHaveAttribute('aria-pressed', 'true')
    await expect.poll(() => backend.api.filter((c) => c.path === '/update_user').map((c) => c.body.character_set_preference).filter(Boolean)).toEqual(['traditional'])
  })

  test('badges stay here only while heroes are off; then they are in the gallery', async ({ page }) => {
    await signedIn(page)
    const progress = { streak: null, badges: ['new_user', 'first_quiz'] }
    await mockBackend(page, { progress })
    await page.goto('/settings')
    await expect(page.getByRole('heading', { name: 'Badges' })).toBeVisible()
    await mockBackend(page, { progress, heroes: heroesBody({ joined: ['lin-chong'] }) })
    await page.goto('/settings')
    await expect(page.getByLabel('Profile name')).toBeVisible()
    await expect(page.getByRole('link', { name: 'Inbox' })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Badges' })).toHaveCount(0)
    await page.goto('/heroes')
    // Closed until asked for (Emily, 2027-01-01).
    const toggle = page.getByRole('button', { name: 'Badges (2)' })
    await expect(toggle).toHaveAttribute('aria-expanded', 'false')
    await expect(page.getByText('First quiz', { exact: true })).toHaveCount(0)
    await toggle.click()
    await expect(page.getByText('First quiz', { exact: true })).toBeVisible()
  })

  test('leads back to the profile', async ({ page }) => {
    await signedIn(page)
    await mockBackend(page)
    await page.goto('/settings')
    await page.getByRole('link', { name: 'Back', exact: true }).click()
    await expect(page).toHaveURL(/\/profile$/)
  })
})

test.describe('daily sentences on the profile', () => {
  test('a sentence written for today\'s word ticks it off', async ({ page }) => {
    const { signedIn: signIn, mockBackend: mock, sentencesSwitchedOn, ACTIVITY } = await import('./support/backend')
    await signIn(page)
    await sentencesSwitchedOn(page)
    const day = ACTIVITY['2026-11-20']
    await mock(page, { activity: { ...ACTIVITY, '2026-11-20': { ...day, review_words: day.review_words.filter((e) => e.sentence) } } })
    await page.goto('/profile')
    await expect(page.getByRole('article').first().getByText('done', { exact: true })).toHaveCount(1)
  })
})

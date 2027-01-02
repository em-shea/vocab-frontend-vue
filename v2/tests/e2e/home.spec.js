import { test, expect } from '@playwright/test'
import { mockBackend, HSK1, HSK2, LEADERBOARD } from './support/backend'

// The home page shipped in Phase 3 without tests. These pin what it already
// does, so later phases cannot quietly break subscribing.

test('shows real sample words for each level', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/')
  await expect(page.getByText('爱护').first()).toBeVisible()
  await expect(page.getByText('to cherish').first()).toBeVisible()
})

test('a new visitor subscribes to a level', async ({ page }) => {
  const backend = await mockBackend(page)
  await page.goto('/')

  const form = page.locator('form').first()
  await expect(form.getByRole('combobox')).toHaveValue(HSK1)
  await form.getByRole('textbox').fill('new@example.com')
  await form.getByRole('button').click()

  // Then emails a sign-in link and moves on to /subscribed (see subscribed.spec.js).
  await expect(page).toHaveURL(/\/subscribed/)
  expect(backend.cognito).toEqual(['SignUp', 'InitiateAuth'])
  const call = backend.api.find((c) => c.path === '/set_subs')
  expect(call.body).toMatchObject({
    cognito_id: 'sub-new',
    email: 'new@example.com',
    subscriptions: [{ list_id: HSK1, list_name: 'HSK Level 1' }]
  })
})

test('an address that is already subscribed is pointed at sign-in, not told it worked', async ({ page }) => {
  const backend = await mockBackend(page, { existingUser: true })
  await page.goto('/')

  const form = page.locator('form').first()
  await form.getByRole('textbox').fill('old@example.com')
  await form.getByRole('button').click()

  await expect(form.getByRole('status')).toContainText('already subscribed')
  expect(backend.api.some((c) => c.path === '/set_subs')).toBe(false)
})

test('a sign-up the bot check refuses says so and creates nothing', async ({ page }) => {
  const backend = await mockBackend(page, { signupToken: null })
  await page.goto('/')

  const form = page.locator('form').first()
  await form.getByRole('textbox').fill('new@example.com')
  await form.getByRole('button').click()

  await expect(form.getByRole('alert')).toContainText('Could not subscribe from this browser')
  expect(backend.cognito).toEqual(['SignUp'])
  expect(backend.api.some((c) => c.path === '/set_subs')).toBe(false)
})

test('switching to traditional characters changes the study content', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/?char=traditional')
  await expect(page.getByText('愛護').first()).toBeVisible()
})

// The home page has two versions from one codebase: the launch page (the
// default, while HEROES_LAUNCHED is false) and the heroes page. `?home=` picks
// one whatever the flag says, so both are tested here.
const VERSIONS = [
  { name: 'launch', path: '/?home=launch' },
  { name: 'heroes', path: '/?home=heroes' }
]

for (const version of VERSIONS) {
  test(`${version.name}: the subscribe form is visible without scrolling on a phone`, async ({ page }) => {
    await mockBackend(page)
    await page.setViewportSize({ width: 390, height: 844 })
    await page.goto(version.path)

    const form = page.locator('form').first()
    await expect(form.getByRole('button', { name: /subscribe/i })).toBeInViewport({ ratio: 1 })
    await expect(form.getByRole('textbox')).toBeInViewport({ ratio: 1 })
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  })

  test(`${version.name}: the prints have no captions; the footer links to the credits page`, async ({ page }) => {
    await mockBackend(page)
    await page.goto(version.path)

    // The print strip before the practice sections became a paper band (2026-11-30).
    expect(await page.locator('img.print__img').count()).toBeGreaterThanOrEqual(1)
    await expect(page.locator('figure:has(img) figcaption')).toHaveCount(0)

    const footer = page.locator('footer.site-footer')
    await expect(footer).toHaveCount(1)
    await expect(footer).not.toContainText('AI')
    await footer.getByRole('link', { name: 'Credits' }).click()
    await expect(page).toHaveURL(/\/credits$/)
    await expect(page.getByRole('heading', { name: 'Woodblock prints' })).toBeVisible()
    await expect(page.getByRole('main')).toContainText('Utagawa Kuniyoshi, One Hundred and Eight Heroes of the Popular Water Margin')
    for (const name of ['CC-CEDICT', 'Arphic Public License', 'game-icons.net', 'SIL Open Font License']) {
      await expect(page.getByRole('link', { name })).toBeVisible()
    }
  })

  test(`${version.name}: practice has its own heading and a section for each kind`, async ({ page }) => {
    await mockBackend(page)
    await page.goto(version.path)

    await expect(page.getByRole('heading', { level: 2, name: 'Practice and track your progress' })).toBeVisible()
    await expect(page.getByText(/ways to study/i)).toHaveCount(0)
    await expect(page.getByRole('heading', { level: 3, name: 'Take quizzes' })).toBeVisible()
    // Practice sentences replaced example sentences in both versions (2026-11-21).
    await expect(page.getByRole('heading', { level: 3, name: 'Use words in sentences' })).toBeVisible()
    await expect(page.getByRole('heading', { level: 3, name: 'See example sentences' })).toHaveCount(0)
  })

  test(`${version.name}: shows an example of the daily email`, async ({ page }) => {
    await mockBackend(page)
    await page.goto(version.path)

    const mail = page.getByRole('figure', { name: 'Example of the daily email' })
    await expect(mail).toContainText("Today's word")
    await expect(mail).not.toContainText('我们要爱护环境。')
    await expect(mail).toContainText('ài hù')
    await expect(mail).toContainText('to cherish; to take care of')
  })

  test(`${version.name}: nothing uses the sprite images, and nothing leads to the upload page`, async ({ page }) => {
    await mockBackend(page)
    await page.goto(version.path)
    await page.evaluate(() => document.fonts.ready)

    const sprites = await page.evaluate(() =>
      [...document.querySelectorAll('*')].filter((el) =>
        /lu-zhishen|wu-song|sprites/.test(getComputedStyle(el).backgroundImage) ||
        /lu-zhishen|wu-song|sprites/.test(el.getAttribute('src') ?? '')).length)
    expect(sprites).toBe(0)
    await expect(page.locator('a[href*="settings"]')).toHaveCount(0)
    await expect(page.getByRole('button', { name: /upload/i })).toHaveCount(0)
  })
}

test('the default page is the launch version', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('One Chinese vocabulary word a day')
})

test('launch: leads with the daily word, has no launching-soon notes, previews the heroes', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/?home=launch')

  await expect(page.getByRole('heading', { level: 1 })).toHaveText('One Chinese vocabulary word a day')
  await expect(page.getByText('Choose your HSK level and get a new word by email every day.')).toBeVisible()
  await expect(page.getByText('Climb the mountain')).toHaveCount(0)
  await expect(page.getByText('替天行道')).toHaveCount(0)
  await expect(page.getByText('Launching soon')).toHaveCount(0)
  await expect(page.getByRole('heading', { level: 2, name: 'Practice daily to unlock the 108 heroes of Water Margin' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Water Margin', exact: true })).toHaveAttribute('href', 'https://en.wikipedia.org/wiki/Water_Margin')
  await page.getByRole('link', { name: 'Sign up and meet the first one today', exact: true }).click()
  await expect(page.locator('#sign-up input[type="email"]')).toBeFocused()
  await expect(page.locator('#sign-up input[type="email"]')).toBeInViewport()
  // Study is only what exists: quizzes, sentences and stroke order. No links for now.
  // Review is not on the home page (Emily, 2026-11-24).
  await expect(page.getByRole('heading', { level: 3, name: 'Take quizzes' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Review past words' })).toHaveCount(0)
  await expect(page.getByRole('heading', { name: /catalog/i })).toHaveCount(0)
})

test('heroes: the full page, with two launching-soon notes', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/?home=heroes')

  await expect(page.getByRole('heading', { level: 1 })).toContainText('Climb the mountain')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Unite the 108')
  // Catalogue and upload. Sentences and handwriting are live.
  await expect(page.getByText('Launching soon', { exact: true })).toHaveCount(2)
  await expect(page.getByRole('heading', { name: 'Learn stroke order' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Choose from a catalog' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Upload your own list' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Collect heroes' })).toBeVisible()
  await expect(page.getByText('A new one joins you for every three days of practice')).toBeVisible()
})

test('the header stays at the top; on a phone the logo, Sign in and cog share one row', async ({ page }) => {
  await mockBackend(page)
  await page.setViewportSize({ width: 390, height: 800 })
  await page.goto('/')
  const brand = page.getByRole('link', { name: /Haohaotiantian/ }).first()
  const cog = page.getByRole('button', { name: 'Settings' })
  const signIn = page.getByRole('link', { name: 'Sign in' })
  const top = async (el) => (await el.boundingBox()).y
  // Same row: vertical centers within a few pixels.
  const mid = async (el) => { const b = await el.boundingBox(); return b.y + b.height / 2 }
  expect(Math.abs(await mid(brand) - await mid(cog))).toBeLessThan(6)
  expect(Math.abs(await mid(brand) - await mid(signIn))).toBeLessThan(6)
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  await page.mouse.wheel(0, 1500)
  await expect.poll(() => top(brand)).toBeLessThan(40)
  await expect(cog).toBeInViewport()
})

test('phones get a tab bar along the bottom; wide screens do not', async ({ page }) => {
  await mockBackend(page)
  await page.setViewportSize({ width: 390, height: 800 })
  await page.goto('/quiz')
  const tabs = page.getByRole('navigation', { name: 'Main sections' })
  await expect(tabs).toBeVisible()
  await expect(tabs.getByRole('link')).toHaveText(['Profile', 'Quiz', 'Sentences', 'Stroke order'])
  await expect(tabs.getByRole('link', { name: 'Quiz' })).toHaveAttribute('aria-current', 'page')
  const box = await tabs.boundingBox()
  expect(box.y + box.height).toBeCloseTo(800, 0)
  await tabs.getByRole('link', { name: 'Sentences' }).click()
  await expect(page).toHaveURL(/\/sentences/)

  await page.setViewportSize({ width: 1120, height: 800 })
  await expect(tabs).toBeHidden()
})

// Levels down the left on desktop, a dropdown on phones; either way the pick
// shows that level's words with an example sentence and sets the subscribe
// form (Emily, 2026-12-14).
test('picking a sample level shows its words and sets the subscribe form', async ({ page }, info) => {
  await mockBackend(page)
  await page.goto('/')
  const samples = page.getByRole('region', { name: 'Sample words' })
  await expect(samples.getByText('我们每天学习汉语。')).toBeAttached()
  if (info.project.name === 'desktop') {
    await page.getByRole('tab', { name: 'HSK Level 2' }).click()
    await expect(page.getByRole('tab', { name: 'HSK Level 2' })).toHaveAttribute('aria-selected', 'true')
  } else {
    await page.locator('#level-pick').selectOption(HSK2)
  }
  await expect(samples.getByText('帮助', { exact: true })).toBeVisible()
  await expect(samples.getByText('我想帮助你。')).toBeVisible()
  await expect(page.locator('form').first().getByRole('combobox')).toHaveValue(HSK2)
})

// Mondays show last week's top 3 instead of this week's barely started board
// (Emily, 2026-12-14); other days show this week.
test('on a Monday the home leaderboard shows last week\'s top 3', async ({ page }) => {
  await mockBackend(page, { leaderboard: { ...LEADERBOARD, today: LEADERBOARD.week_start } })
  await page.goto('/')
  const board = page.locator('.home-board')
  await expect(board.getByRole('heading', { name: "Last week's top 3" })).toBeVisible()
  await expect(board.getByText('小安').first()).toBeVisible()
  await expect(board.getByRole('heading', { name: 'This week' })).toHaveCount(0)
})

test('on other days the home leaderboard shows this week', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/')
  const board = page.locator('.home-board')
  await expect(board.getByText('林冲').first()).toBeVisible()
  await expect(board.getByRole('heading', { name: "Last week's top 3" })).toHaveCount(0)
})

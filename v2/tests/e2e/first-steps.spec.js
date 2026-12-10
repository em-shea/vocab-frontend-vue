import { test, expect } from '@playwright/test'
import { mockBackend, signedIn, userActivity, streakFixture, HSK1 } from './support/backend'

// The first-steps checklist on the profile (Emily, 2026-11-30).
const progress = (badges) => ({
  lists: [{ list_id: HSK1, total: 150, seen: 48, proficient: 6 }],
  proficient_rule: { min_quiz_answers: 2, min_quiz_accuracy: 0.8, sentence: true, stroke_order: true, quizzes_only_before: '2026-11-23' },
  streak: streakFixture(),
  badges
})

test.beforeEach(async ({ page }) => { await signedIn(page) })

test('a new learner sees four steps, each linking to its page', async ({ page }) => {
  await mockBackend(page, { userActivity: userActivity(), quizzes: [], progress: progress(['new_user']) })
  await page.goto('/profile')
  const steps = page.getByRole('region', { name: /Getting started/ })
  await expect(steps).toBeVisible()
  await expect(steps.getByRole('listitem')).toHaveCount(4)
  await steps.getByRole('link', { name: 'Take a quiz' }).click()
  await expect(page).toHaveURL(/\/quiz/)
})

test('badges tick steps off, and Hide keeps it away on this device', async ({ page }) => {
  await mockBackend(page, { userActivity: userActivity(), quizzes: [], progress: progress(['new_user', 'first_quiz']) })
  await page.goto('/profile')
  const steps = page.getByRole('region', { name: /Getting started/ })
  await expect(steps.getByRole('link', { name: 'Take a quiz' })).toHaveCount(0)
  // The quiz step shows the badge it earned.
  await expect(steps.getByRole('listitem').nth(1).locator('.badge')).toHaveCount(1)
  await expect(steps.locator('.badge')).toHaveCount(1)
  await steps.getByRole('button', { name: 'Hide' }).click()
  await expect(steps).toHaveCount(0)
  await page.reload()
  await expect(page.getByRole('heading', { name: /Today's words?/ })).toBeVisible()
  await expect(page.getByRole('region', { name: /Getting started/ })).toHaveCount(0)
})

test('an existing learner who has done everything never sees it', async ({ page }) => {
  const activity = { ...userActivity(), public_profile: true }
  await mockBackend(page, {
    userActivity: activity,
    quizzes: [],
    progress: progress(['new_user', 'first_quiz', 'first_sentence', 'first_stroke_order'])
  })
  await page.goto('/profile')
  await expect(page.getByRole('heading', { name: /Today's words?/ })).toBeVisible()
  await expect(page.getByRole('region', { name: /Getting started/ })).toHaveCount(0)
})

test('finishing every step brings a well-done message linking to their place on the leaderboard', async ({ page }) => {
  // Seen unfinished on this device earlier, now all done.
  await page.addInitScript(() => localStorage.setItem('hhtt.firstStepsSeen', '1'))
  await mockBackend(page, {
    userActivity: { ...userActivity(), public_profile: true, public_handle: 'k7mq2xpa' },
    quizzes: [],
    progress: progress(['new_user', 'first_quiz', 'first_sentence', 'first_stroke_order'])
  })
  await page.goto('/profile')
  const card = page.getByRole('region', { name: '成功！' })
  await expect(card).toContainText('Check out your badges, and keep practicing each day to climb the leaderboard.')
  // Every earned badge in a line, New learner included (Emily, 2026-12-09).
  await expect(card.locator('.badge')).toHaveCount(4)
  await expect(card.getByRole('link', { name: 'Leaderboard' })).toHaveAttribute('href', '/leaderboard#you')
  await expect(card.getByRole('link', { name: 'Your profile' })).toHaveAttribute('href', '/u/k7mq2xpa')
  await card.getByRole('button', { name: 'Hide' }).click()
  await expect(card).toHaveCount(0)
})

test('seeing the unfinished list marks it seen on this device', async ({ page }) => {
  await mockBackend(page, { userActivity: userActivity(), quizzes: [], progress: progress(['new_user']) })
  await page.goto('/profile')
  await expect(page.getByRole('region', { name: /Getting started/ })).toBeVisible()
  // Records when it was first shown, for hiding it a few days later.
  expect(Number(await page.evaluate(() => localStorage.getItem('hhtt.firstStepsSeen')))).toBeGreaterThan(1)
})

test('on a phone, the badges never make the page scroll sideways', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.addInitScript(() => localStorage.setItem('hhtt.firstStepsSeen', '1'))
  for (const badges of [['new_user', 'first_quiz', 'first_sentence'], ['new_user', 'first_quiz', 'first_sentence', 'first_stroke_order']]) {
    await mockBackend(page, { userActivity: { ...userActivity(), public_profile: badges.length === 4, public_handle: 'k7mq2xpa' }, quizzes: [], progress: progress(badges) })
    await page.goto('/profile')
    await expect(page.locator('.steps')).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  }
})

test('on a wide screen it sits in the narrow column, above Your lists', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 })
  await mockBackend(page, { userActivity: userActivity(), quizzes: [], progress: progress(['new_user']) })
  await page.goto('/profile')
  const card = await page.getByRole('region', { name: /Getting started/ }).boundingBox()
  const word = await page.getByRole('heading', { name: /^Today's words?$/ }).boundingBox()
  const lists = await page.getByRole('heading', { name: 'Your lists' }).boundingBox()
  expect(card.x).toBeGreaterThan(word.x + word.width)
  expect(card.width).toBeLessThan(1280 / 2)
  expect(card.y).toBeLessThan(lists.y)
})

test('hidden on a wide screen, Your lists lines up with today\'s word', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 })
  await page.addInitScript(() => localStorage.setItem('hhtt.firstStepsHidden', '1'))
  await mockBackend(page, { userActivity: userActivity(), quizzes: [], progress: progress(['new_user']) })
  await page.goto('/profile')
  const lists = page.getByRole('heading', { name: 'Your lists' })
  await expect(lists).toBeVisible()
  const word = await page.getByRole('heading', { name: /^Today's words?$/ }).boundingBox()
  expect(Math.abs((await lists.boundingBox()).y - word.y)).toBeLessThan(2)
})

test('unfinished, it hides itself two weeks after it first appeared', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('hhtt.firstStepsSeen', String(Date.now() - 14 * 24 * 60 * 60 * 1000 - 1000)))
  await mockBackend(page, { userActivity: userActivity(), quizzes: [], progress: progress(['new_user']) })
  await page.goto('/profile')
  await expect(page.getByRole('heading', { name: 'Your lists' })).toBeVisible()
  await expect(page.getByRole('region', { name: /Getting started/ })).toHaveCount(0)
})

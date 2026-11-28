import { test, expect } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { mockBackend, QUIZ_REVIEW } from './support/backend'

// Writing questions (Emily, 2026-11-28): meaning and pinyin shown, characters
// written from memory in blank boxes; right at 80% of strokes or more. On by
// default, off in quiz settings. Math.random is pinned low here so every
// question is a writing one.

const strokesOf = (char) => JSON.parse(readFileSync(
  fileURLToPath(new URL(`../../node_modules/hanzi-writer-data/${char}.json`, import.meta.url)), 'utf8'))

async function write (page, char) {
  const box = await page.getByRole('img', { name: `Writing box for ${char}` }).boundingBox()
  const padding = Math.round(box.width * 0.06)
  const scale = (box.width - 2 * padding) / 1024
  const at = ([x, y]) => [box.x + padding + x * scale, box.y + padding + (900 - y) * scale]
  for (const median of strokesOf(char).medians) {
    const [first, ...rest] = median.map(at)
    await page.mouse.move(...first)
    await page.mouse.down()
    for (const point of rest) await page.mouse.move(...point, { steps: 4 })
    await page.mouse.up()
    await page.waitForTimeout(120)
  }
}

const boxChars = async (page) => {
  await expect(page.getByRole('img', { name: /^Writing box for / }).first()).toBeVisible()
  return (await page.getByRole('img', { name: /^Writing box for / }).evaluateAll(
  (els) => els.map((el) => el.getAttribute('aria-label').replace('Writing box for ', ''))))
}

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => { Math.random = () => 0.01 })
})

test('a writing question: write the characters from the meaning and pinyin', async ({ page }) => {
  await mockBackend(page, { review: QUIZ_REVIEW })
  await page.goto('/quiz?ques=5')
  await expect(page.getByText('Write the characters')).toBeAttached() // screen readers only
  await expect(page.locator('.question__options')).toHaveCount(0)

  const chars = await boxChars(page)
  expect(chars.length).toBeGreaterThan(0)
  const word = QUIZ_REVIEW[Object.keys(QUIZ_REVIEW)[0]].find((e) => e.word.simplified === chars.join(''))
  await expect(page.locator('.question__prompt')).toHaveText(word.word.definition)
  await expect(page.locator('.question__pinyin')).toHaveText(word.word.pinyin)

  for (const c of chars) await write(page, c)
  await expect(page.locator('.question__grade')).toHaveText(/100% \(\d+\/\d+\) strokes correct/)
  await expect(page.locator('.question__revealed')).toBeVisible()
  await expect(page.getByRole('status').filter({ hasText: 'Correct' })).toBeAttached()
  await expect(page.getByRole('button', { name: 'Next question' })).toBeVisible()
})

test('Show answer gives up: counted wrong and the characters are shown', async ({ page }) => {
  await mockBackend(page, { review: QUIZ_REVIEW })
  await page.goto('/quiz?ques=5')
  const chars = await boxChars(page)
  // The characters' line is held blank, so revealing it moves nothing.
  await expect(page.locator('.question__revealed')).toBeHidden()
  const top = () => page.locator('.question__write').first().evaluate((el) => el.getBoundingClientRect().top + window.scrollY)
  const before = await top()
  await page.getByRole('button', { name: 'Show answer' }).click()
  await expect(page.locator('.question__revealed')).toHaveText(chars.join(''))
  await expect(page.locator('.question__revealed')).toBeVisible()
  expect(await top()).toBe(before)
  // The learner's own boxes stay, with no outline.
  await expect(page.locator('.question__write').first().getByRole('img', { name: /^Writing box for / })).toHaveCount(chars.length)
  await expect(page.getByRole('button', { name: 'Next question' })).toBeVisible()
  // The test boxes go; outlined practice boxes take their place, not filled in.
  await expect(page.getByText('Practice writing it (no points).')).toBeVisible()
  await expect(page.locator('.question__practice').getByRole('img', { name: /^Writing box for / })).toHaveCount(chars.length)
  await expect(page.locator('.question__practice').getByRole('button', { name: 'Show stroke order' }).first()).toBeVisible()

})

test('turned off in quiz settings, every question is multiple choice again', async ({ page }) => {
  await mockBackend(page, { review: QUIZ_REVIEW })
  await page.goto('/quiz?ques=5')
  await page.getByRole('button', { name: 'Change quiz' }).click()
  const box = page.getByRole('checkbox', { name: 'Include writing questions' })
  await expect(box).toBeChecked()
  await box.uncheck()
  await page.getByRole('button', { name: 'Start' }).click()
  await expect(page.locator('.question__options')).toBeVisible()
  await expect(page.getByText('Write the characters')).toHaveCount(0)
  expect(await page.evaluate(() => window.localStorage.getItem('hhtt.quizWriting'))).toBe('off')
})

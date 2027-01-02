import { test, expect } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { mockBackend, signedIn, userActivity, daysAgo, HSK1, HSK2 } from './support/backend.js'

// Writing whole words stroke by stroke runs close to the usual 30 seconds on a slow
// machine.
test.describe.configure({ timeout: 90000 })

// Handwriting practice: each character of today's words is written stroke by
// stroke in Hanzi Writer. The stroke data is served from the installed
// hanzi-writer-data package (see support/backend.js).

const strokesOf = (char) => JSON.parse(readFileSync(
  fileURLToPath(new URL(`../../node_modules/hanzi-writer-data/${char}.json`, import.meta.url)), 'utf8'))

// Draw a character by tracing each stroke's centre line. Hanzi Writer's data
// is in a 1024 box with y pointing up from a baseline of 900.
// `only` draws just that stroke; `shift` moves one stroke ([index, dx, dy] in the data's 1024 units).
async function write (page, char, { shift = null, only = null } = {}) {
  const box = await page.getByRole('img', { name: `Writing box for ${char}` }).boundingBox()
  const padding = Math.round(box.width * 0.06)
  const scale = (box.width - 2 * padding) / 1024
  const at = (dx, dy) => ([x, y]) => [box.x + padding + (x + dx) * scale, box.y + padding + (900 - y - dy) * scale]
  for (const [i, median] of strokesOf(char).medians.entries()) {
    if (only !== null && only !== i) continue
    const [dx, dy] = shift && shift[0] === i ? [shift[1], shift[2]] : [0, 0]
    const [first, ...rest] = median.map(at(dx, dy))
    await page.mouse.move(...first)
    await page.mouse.down()
    for (const point of rest) await page.mouse.move(...point, { steps: 4 })
    await page.mouse.up()
    await page.waitForTimeout(120)
  }
}

test('writing every character of a word saves it and marks it done', async ({ page }) => {
  await signedIn(page)
  const backend = await mockBackend(page, { userActivity: userActivity() })
  await page.goto('/write')

  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Stroke order')
  // The word is named by pinyin and meaning; its characters are only in the boxes.
  await expect(page.getByRole('heading', { name: 'ài hù' })).toBeVisible()
  await expect(page.getByRole('heading', { name: /爱护/ })).toHaveCount(0)
  // Learn is open first; Test is closed.
  await expect(page.getByRole('button', { name: 'Practice', exact: true }).first()).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByRole('button', { name: 'Test', exact: true }).first()).toHaveAttribute('aria-pressed', 'false')
  await expect(page.getByRole('img', { name: 'Writing box for 爱' })).toBeVisible()
  await expect(page.getByRole('img', { name: 'Writing box for 护' })).toBeVisible()
  await expect.poll(() => backend.strokes.sort()).toEqual(['护', '爱'].sort())

  await write(page, '爱')
  await expect(page.getByText('爱 written.')).toBeAttached()
  expect(backend.api.filter((c) => c.path === '/writing')).toHaveLength(0) // not until the word is done

  await write(page, '护')
  await expect(page.locator('.day__done').first()).toHaveText('done')
  const call = backend.api.find((c) => c.method === 'POST' && c.path === '/writing')
  expect(call.body).toMatchObject({ list_id: HSK1, characters: '爱护', character_set: 'simplified' })
  expect(call.body.date).toMatch(/^\d{4}-\d{2}-\d{2}$/)

  // Finishing Learn shows the score and stays on Learn; a button opens Test.
  await expect(page.locator('.grade__detail').first()).toContainText('strokes)')
  await page.waitForTimeout(1500)
  await expect(page.getByRole('button', { name: 'Practice', exact: true }).first()).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByRole('button', { name: 'Test', exact: true }).first()).toHaveAttribute('aria-pressed', 'false')
  await page.getByRole('button', { name: 'Now test your memory' }).first().click()
  await expect(page.getByRole('button', { name: 'Test', exact: true }).first()).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByRole('button', { name: 'Test', exact: true }).first()).toBeFocused()
})

test('a test is graded: every stroke right with no hints is perfect, a hint costs', async ({ page }) => {
  await page.addInitScript(() => window.localStorage.setItem('hhtt.writeTestUnlocked', '1'))
  await signedIn(page)
  const backend = await mockBackend(page, { userActivity: userActivity() })
  await page.goto('/write')

  // Every word opens on Learn, even once Test is unlocked (Emily, 2026-12-11).
  await expect(page.getByRole('button', { name: 'Practice', exact: true }).first()).toHaveAttribute('aria-pressed', 'true')
  await page.getByRole('button', { name: 'Test', exact: true }).first().click()
  await expect(page.getByRole('button', { name: 'Test', exact: true }).first()).toHaveAttribute('aria-pressed', 'true')
  await expect.poll(() => [...new Set(backend.strokes)].sort()).toEqual(['护', '爱'].sort())

  await write(page, '爱')
  await write(page, '护')
  // The score sits under the boxes (Emily, 2026-11-30);
  // Done shows only in Learn (2026-12-11).
  const result = page.locator('.word__result').first()
  await expect(result).not.toContainText('Done')
  await expect(result).toContainText('100% (17 of 17 strokes)')
  // Praise for doing well (Emily, 2026-12-29).
  await expect(result).toContainText('太棒了！')
  expect(backend.api.filter((c) => c.method === 'POST' && c.path === '/writing')).toHaveLength(1)

  // Try again with a hint on the first stroke of 爱: 9 of its 10 strokes and
  // all 7 of 护's count, 16 of 17.
  await page.getByRole('button', { name: 'Try again' }).click()
  await expect(page.locator('.grade__detail')).toHaveCount(0)
  await page.getByRole('button', { name: 'Hint' }).first().click()
  await write(page, '爱')
  await write(page, '护')
  await expect(page.locator('.word__result').first()).toContainText('94% (16 of 17 strokes)')
  await expect(page.locator('.word__result').first()).toContainText('写得很好！')

  // Under 80% there is only the score.
  await page.getByRole('button', { name: 'Try again' }).click()
  const strokes = { 爱: strokesOf('爱').medians.length }
  for (let i = 0; i < 5; i++) {
    await page.getByRole('button', { name: 'Hint' }).first().click()
    await write(page, '爱', { only: i })
  }
  for (let i = 5; i < strokes['爱']; i++) await write(page, '爱', { only: i })
  await write(page, '护')
  await expect(page.locator('.word__result').first()).toContainText('71% (12 of 17 strokes)')
  await expect(page.locator('.grade__praise')).toHaveCount(0)
})

test('earlier words are there too, closed until opened, and saved under their own day', async ({ page }) => {
  await signedIn(page)
  const backend = await mockBackend(page, { userActivity: userActivity() })
  await page.goto('/write')
  await expect(page.getByRole('heading', { level: 2, name: "Today's words" })).toBeVisible()
  await expect(page.locator('.day')).toHaveCount(2)
  const earlier = page.locator('.day').nth(1).locator('.word')
  await expect(earlier.getByRole('heading', { name: 'xué xí' })).toBeVisible()
  await expect(earlier.getByRole('img')).toHaveCount(0)
  for (const name of ['Practice', 'Test']) await expect(earlier.getByRole('button', { name, exact: true })).toHaveAttribute('aria-pressed', 'false')
  await earlier.getByRole('button', { name: 'Practice', exact: true }).click()
  await expect(earlier.getByRole('button', { name: 'Practice', exact: true })).toBeFocused()
  await expect(earlier.getByRole('img', { name: 'Writing box for 学' })).toBeVisible()
  await earlier.getByRole('img', { name: 'Writing box for 习' }).scrollIntoViewIfNeeded()
  await write(page, '学')
  await write(page, '习')
  await expect(page.locator('.day__done').nth(1)).toHaveText('done')
  await expect(page.locator('.day__done').first()).toHaveText('not done yet')
  const call = backend.api.find((c) => c.method === 'POST' && c.path === '/writing')
  expect(call.body).toMatchObject({ characters: '学习', date: daysAgo(1) })
})

test('an earlier word can go straight to Test', async ({ page }) => {
  await signedIn(page)
  await mockBackend(page, { userActivity: userActivity() })
  await page.goto('/write')
  const earlier = page.locator('.day').nth(1).locator('.word')
  await earlier.getByRole('button', { name: 'Test', exact: true }).click()
  await expect(earlier.getByRole('button', { name: 'Test', exact: true })).toHaveAttribute('aria-pressed', 'true')
  await expect(earlier.getByText('Write each character from memory.')).toBeVisible()
  await expect(earlier.getByRole('button', { name: 'Hint' })).toHaveCount(2)
})

test('opening Learn closes Test, so the outlines are never beside a test', async ({ page }) => {
  await page.addInitScript(() => window.localStorage.setItem('hhtt.writeTestUnlocked', '1'))
  await signedIn(page)
  await mockBackend(page, { userActivity: userActivity() })
  await page.goto('/write')
  await page.getByRole('button', { name: 'Test', exact: true }).first().click()
  await page.getByRole('button', { name: 'Practice', exact: true }).first().click()
  await expect(page.getByRole('button', { name: 'Test', exact: true }).first()).toHaveAttribute('aria-pressed', 'false')
  await expect(page.locator('[id^="test-"]')).toHaveCount(0)
  await expect(page.locator('[id^="learn-"]').first()).toBeVisible()
})

test('a word already practised shows as done', async ({ page }) => {
  await signedIn(page)
  const ua = userActivity()
  const activity = ua.activity
  const today = Object.keys(activity).sort().at(-1)
  activity[today].review_words[0].written = true
  await mockBackend(page, { userActivity: ua })
  await page.goto('/write')
  await expect(page.locator('.day__done').first()).toHaveText('done')
})

test('stroke data that will not load says so', async ({ page }) => {
  await signedIn(page)
  await mockBackend(page, { userActivity: userActivity(), strokesFail: true })
  await page.goto('/write')
  await expect(page.getByText("Couldn't load the strokes for 爱.", { exact: false })).toBeVisible()
})

test('signed out, the latest words of any list to practise, nothing saved', async ({ page }) => {
  // Learn first even on a device where an account has unlocked Test.
  await page.addInitScript(() => window.localStorage.setItem('hhtt.writeTestUnlocked', '1'))
  const backend = await mockBackend(page)
  await page.goto('/write')
  await expect(page.getByText('to practice the stroke order of your own words.')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Practice', exact: true }).first()).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByRole('button', { name: 'Test', exact: true }).first()).toHaveAttribute('aria-pressed', 'false')
  await expect(page.getByRole('heading', { name: 'ài hù' })).toBeVisible()
  await expect(page.getByRole('img', { name: 'Writing box for 爱' })).toBeVisible()

  await page.getByLabel('Vocab list').selectOption(HSK2)
  await expect(page.getByRole('heading', { name: 'bāng zhù' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'ài hù' })).toHaveCount(0)
  expect(backend.api.some((c) => ['/writing', '/user_activity'].includes(c.path))).toBe(false)
})

test('a right-shaped stroke a little out of place still counts', async ({ page }) => {
  // Two strokes of 护 drawn about a fifth of the box away from where they
  // belong: both rejected at Hanzi Writer's default leniency, accepted at ours
  // (lib/writing LENIENCY).
  await page.addInitScript(() => window.localStorage.setItem('hhtt.writeTestUnlocked', '1'))
  await signedIn(page)
  await mockBackend(page, { userActivity: userActivity() })
  await page.goto('/write')
  await page.getByRole('button', { name: 'Test', exact: true }).first().click()
  await expect(page.getByRole('img', { name: 'Writing box for 护' })).toBeVisible()
  await page.waitForTimeout(500)
  await write(page, '爱')
  await write(page, '护', { shift: [4, 0, 220] })
  await expect(page.locator('.word__result').first()).toContainText(/% \(\d+ of 17 strokes\)/)
  await page.getByRole('button', { name: 'Try again' }).click()
  await write(page, '爱')
  await write(page, '护', { shift: [6, -240, 0] })
  await expect(page.locator('.word__result').first()).toContainText(/% \(\d+ of 17 strokes\)/)
})

test('Test has no outline but keeps the dashed guides (Emily, 2026-12-11)', async ({ page }) => {
  await signedIn(page)
  await mockBackend(page, { userActivity: userActivity() })
  await page.goto('/write')
  const word = page.locator('.word').first()
  await expect(word.locator('.practice__grid').first()).toBeVisible()
  await word.getByRole('button', { name: 'Test', exact: true }).click()
  await expect(word.getByRole('img', { name: 'Writing box for 爱' })).toBeVisible()
  await expect(word.locator('.practice__grid').first()).toBeVisible()
})

test('Write it again waits for the first stroke (Emily, 2026-12-29)', async ({ page }) => {
  await signedIn(page)
  await mockBackend(page, { userActivity: userActivity() })
  await page.goto('/write')
  await expect(page.getByRole('button', { name: 'Show stroke order' }).first()).toBeEnabled()
  const again = page.getByRole('button', { name: 'Write it again' })
  await expect(again).toHaveCount(0)
  await write(page, '爱', { only: 0 })
  await expect(again).toHaveCount(1) // only the character begun
  await again.click()
  await expect(again).toHaveCount(0)
})

// The box stayed blank and ignored every stroke until "Test yourself" was
// tapped (Robert's feedback, 2027-01-01).
test('after Show stroke order plays, the box can be written in straight away', async ({ page }) => {
  await signedIn(page)
  await mockBackend(page, { userActivity: userActivity() })
  await page.goto('/write')
  const show = page.getByRole('button', { name: 'Show stroke order' }).first()
  await show.click()
  await expect(show).toBeDisabled()
  await expect(show).toBeEnabled({ timeout: 25000 })
  await page.waitForTimeout(500) // the drawn character fades out
  await write(page, '爱')
  await expect(page.getByText('爱 written.')).toBeAttached()
})

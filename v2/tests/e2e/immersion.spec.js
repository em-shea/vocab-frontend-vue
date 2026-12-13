import { test, expect } from '@playwright/test'
import { mockBackend } from './support/backend.js'

// 中文 (immersion) mode shows each HSK word's Chinese definition in place of
// the English (src/data/cn-definitions*.json), in the reader's character set.

test('word cards show the Chinese definition in 中文 mode', async ({ page }) => {
  // The review page: the profile would switch to the account's saved language.
  await mockBackend(page)
  await page.goto('/review?lang=cn')
  const card = page.getByRole('article').filter({ hasText: '爱护' }).first()
  await expect(card).toContainText('爱护')
  await expect(card.locator('.word__definition')).not.toContainText('cherish')
  await expect(card.locator('.word__definition')).toHaveText(/[一-鿿]/)
})

test('English mode keeps the English definition', async ({ page }) => {
  await mockBackend(page)
  await page.goto('/review?lang=en')
  await expect(page.getByRole('article').filter({ hasText: '爱护' }).first().locator('.word__definition')).toContainText('cherish')
})

test('the Switch to English link in 中文 emails saves English to the account', async ({ page }) => {
  // Emily, 2026-12-11: for someone who chose 中文 by accident.
  const { signedIn, userActivity } = await import('./support/backend.js')
  await signedIn(page)
  const updates = []
  await mockBackend(page, { userActivity: { ...userActivity(), language_preference: 'cn' } })
  await page.route('**/update_user', async (route) => {
    updates.push(route.request().postDataJSON())
    await route.fulfill({ json: { success: true } })
  })
  await page.goto('/profile?lang=en&keep=1')
  await expect(page.getByRole('heading', { name: 'Getting started' }).or(page.getByText('Your lists')).first()).toBeVisible()
  await expect.poll(() => updates.some((u) => u.language_preference === 'en')).toBe(true)
  await expect(page.locator('html')).toHaveAttribute('lang', /en/)
})

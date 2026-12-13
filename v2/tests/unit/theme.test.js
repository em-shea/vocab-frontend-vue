import { describe, it, expect, beforeEach, vi } from 'vitest'

function setSystemDark (dark) {
  window.matchMedia = vi.fn().mockReturnValue({ matches: dark, addEventListener: vi.fn() })
}

describe('theme', () => {
  beforeEach(() => { vi.resetModules(); delete document.documentElement.dataset.theme })

  it('follows the device when set to auto', async () => {
    setSystemDark(true)
    const { applyTheme } = await import('../../src/lib/theme')
    applyTheme('system')
    expect(document.documentElement.dataset.theme).toBe('dark')
  })

  it('an explicit choice beats the device', async () => {
    setSystemDark(true)
    const { applyTheme } = await import('../../src/lib/theme')
    applyTheme('light')
    expect(document.documentElement.dataset.theme).toBe('light')
  })

  it('unknown values fall back to auto', async () => {
    setSystemDark(false)
    const { normaliseTheme } = await import('../../src/lib/theme')
    expect(normaliseTheme('purple')).toBe('system')
    expect(normaliseTheme(undefined)).toBe('system')
  })
})

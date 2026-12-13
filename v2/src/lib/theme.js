// Light, dark, or follow the device (Emily, 2026-11-28).
//
// The choice is stored with the other preferences in localStorage
// ('hhtt.preferences'.theme). The resolved theme is written to
// <html data-theme>, which tokens.css keys the dark palette off. index.html
// runs the same resolution inline before the app loads so a dark-mode visitor
// never sees a flash of cream.

export const THEMES = ['system', 'light', 'dark']

const GROUND = { light: '#FAF5EA', dark: '#14182B' }

const media = typeof window !== 'undefined' && window.matchMedia
  ? window.matchMedia('(prefers-color-scheme: dark)')
  : null

export function normaliseTheme (value) {
  return THEMES.includes(value) ? value : 'system'
}

export function resolveTheme (choice) {
  const c = normaliseTheme(choice)
  if (c === 'system') return media?.matches ? 'dark' : 'light'
  return c
}

export function applyTheme (choice) {
  if (typeof document === 'undefined') return
  const resolved = resolveTheme(choice)
  document.documentElement.dataset.theme = resolved
  // The browser bar and the phone status bar follow the page ground.
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', GROUND[resolved])
}

let listening = null
/** Re-applies when the device switches while the choice is "system". */
export function watchSystemTheme (getChoice) {
  if (!media || listening) return
  listening = () => { if (normaliseTheme(getChoice()) === 'system') applyTheme('system') }
  media.addEventListener?.('change', listening)
}

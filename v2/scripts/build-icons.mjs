// Renders the app icons (public/icons/red-2 and pale-2). Run: node scripts/build-icons.mjs
// Uses the installed Chrome via Playwright.
//
// Draws them from the nav's 好 mark: white brush 好 on vermilion (production),
// and the same mark on pale red in public/icons/pale-2, so a staging install is
// easy to tell apart on a phone. vite.config.js picks the set by build mode.
import { chromium } from '@playwright/test'
import { fileURLToPath } from 'node:url'
import { mkdirSync, readFileSync } from 'node:fs'
const here = (p) => fileURLToPath(new URL(p, import.meta.url))
const out = here('../public/icons')
// The same drawn shape as the header's logo, centered by its ink.
const mark = readFileSync(here('../src/components/BrandMark.vue'), 'utf8').match(/<path d="([^"]+)"/)[1]
const html = (size, inset, bg) => {
  const box = size * (1 - 2 * inset) * 0.86
  const at = (size - box) / 2
  return `<!doctype html><html><head><style>html,body{margin:0;background:${bg}}svg{display:block}</style></head><body>
<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}"><path fill="#fff" transform="translate(${at} ${at}) scale(${box / 100})" d="${mark}"/></svg></body></html>`
}
const icons = [
  ['icon-192.png', 192, 0.08],
  ['icon-512.png', 512, 0.08],
  // Maskable icons get cropped to a circle (Android) or squircle (macOS, which also
  // shrinks it): the mark is as big as fits, its strokes inside the middle 80% circle.
  ['icon-maskable-512.png', 512, 0.1],
  ['apple-touch-icon.png', 180, 0.1],
  ['favicon-32.png', 32, 0.02]
]
const sets = [
  // Changing how these look? Use new folder names: browsers keep icons for a year.
  // The files directly in public/icons are the first set (好 slightly low), kept
  // for apps installed with them.
  ['/red-2', '#C93F1F'],
  ['/pale-2', '#E8907C']
]
const browser = await chromium.launch({ channel: 'chrome' })
const page = await browser.newPage()
for (const [dir, bg] of sets) {
  mkdirSync(out + dir, { recursive: true })
  for (const [name, size, inset] of icons) {
    await page.setViewportSize({ width: size, height: size })
    await page.setContent(html(size, inset, bg))
    // Let the resized viewport lay out before capturing, or a small icon can
    // come out with the glyph half-drawn.
    await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))))
    await page.screenshot({ path: `${out}${dir}/${name}` })
  }
}
await browser.close()

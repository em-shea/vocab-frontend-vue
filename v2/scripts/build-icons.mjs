// Renders the app icons (public/icons). Run: node scripts/build-icons.mjs
// Uses the installed Chrome via Playwright.
//
// Draws them from the nav's 好 mark: white brush 好 on vermilion (production),
// and the same mark on pale red in public/icons/staging-pale, so a staging install is
// easy to tell apart on a phone. vite.config.js picks the set by build mode.
import { chromium } from '@playwright/test'
import { fileURLToPath } from 'node:url'
import { mkdirSync, readFileSync } from 'node:fs'
const here = (p) => fileURLToPath(new URL(p, import.meta.url))
const out = here('../public/icons')
// Inlined: a page made with setContent may not load fonts from file:// URLs.
const font = 'data:font/woff2;base64,' + readFileSync(here('../src/assets/fonts/MaShanZheng-400.woff2')).toString('base64')
const html = (size, inset, bg) => `<!doctype html><html><head><style>
@font-face { font-family: Brush; src: url('${font}') format('woff2'); }
html,body{margin:0;width:${size}px;height:${size}px;background:${bg}}
div{width:100%;height:100%;display:grid;place-items:center;font-family:Brush;color:#fff;
font-size:${Math.round(size * (1 - 2 * inset) * 0.86)}px;line-height:1}
span{transform:translateY(${Math.round(size * 0.02)}px)}
</style></head><body><div><span>好</span></div></body></html>`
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
  ['', '#C93F1F'],
  // Changing these colors? Rename the folder too: browsers keep icons for a year.
  ['/staging-pale', '#E8907C']
]
const browser = await chromium.launch({ channel: 'chrome' })
const page = await browser.newPage()
for (const [dir, bg] of sets) {
  mkdirSync(out + dir, { recursive: true })
  for (const [name, size, inset] of icons) {
    await page.setViewportSize({ width: size, height: size })
    await page.setContent(html(size, inset, bg))
    await page.evaluate(() => document.fonts.ready)
    // Let the resized viewport lay out before capturing, or a small icon can
    // come out with the glyph half-drawn.
    await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))))
    await page.screenshot({ path: `${out}${dir}/${name}` })
  }
}
await browser.close()

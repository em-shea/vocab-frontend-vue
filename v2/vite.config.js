import { fileURLToPath, URL } from 'node:url'
import { readFileSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { VitePWA } from 'vite-plugin-pwa'

// Installable app (PWA). Decided 2026-11-13: stay a website, shipped as a PWA.
//
// What the service worker keeps:
//  - the app itself (HTML, JS, CSS, icons), stored at install, so the site
//    opens instantly and its pages still load offline;
//  - fonts and images, stored the first time they are used (fonts total about
//    6.5 MB across the HSK subsets, too much to fetch up front).
// What it never keeps: anything from the API or the audio bucket. Those are
// other origins and always go to the network, so words, quizzes and the
// profile are never stale. Offline, screens show their usual load errors and
// App.vue says the reader is offline.
//
// New versions install in the background, take over at once, and the page
// reloads at the next change of screen (registerType 'autoUpdate', see src/lib/appUpdate.js). Deploys must serve sw.js and index.html
// uncached so browsers notice them (see deploy notes in the project status).
const pwa = (iconDir, stagingName) => VitePWA({
  registerType: 'autoUpdate',
  // Registered from src/lib/appUpdate.js, which also reloads the page onto a
  // new version and checks for one whenever the app returns to the screen.
  injectRegister: false,
  manifest: {
    name: stagingName || 'Haohaotiantian',
    short_name: stagingName || 'HHTT',
    description: 'A Chinese vocabulary word a day, with quizzes and practice sentences.',
    lang: 'en',
    start_url: '/',
    scope: '/',
    display: 'standalone',
    background_color: '#FAF5EA',
    // Cream, so the phone's status and navigation bars match the page (Emily, 2026-11-27).
    theme_color: '#FAF5EA',
    icons: [
      { src: `${iconDir}/icon-192.png`, sizes: '192x192', type: 'image/png' },
      { src: `${iconDir}/icon-512.png`, sizes: '512x512', type: 'image/png' },
      { src: `${iconDir}/icon-maskable-512.png`, sizes: '512x512', type: 'image/png', purpose: 'maskable' }
    ]
  },
  workbox: {
    globPatterns: ['**/*.{html,js,css}', `${iconDir.slice(1)}/*.png`],
    // Example sentences (src/data/examples, about 1 MB gzipped in all) are
    // cached as they are opened, not at install.
    globIgnores: ['**/examples-*.js'],
    navigateFallback: '/index.html',
    // Daily word notifications (public/push-sw.js).
    importScripts: ['/push-sw.js'],
    cleanupOutdatedCaches: true,
    // A new version takes over as soon as it has downloaded. The plugin only sets
    // these itself when it injects its own registration, which is off above.
    skipWaiting: true,
    clientsClaim: true,
    runtimeCaching: [
      {
        urlPattern: ({ url, sameOrigin }) => sameOrigin && url.pathname.startsWith('/fonts/'),
        handler: 'CacheFirst',
        options: { cacheName: 'fonts', expiration: { maxEntries: 100, maxAgeSeconds: 60 * 60 * 24 * 365 } }
      },
      {
        urlPattern: ({ url, sameOrigin }) => sameOrigin && /\.(?:jpg|jpeg|png|webp|gif)$/.test(url.pathname),
        handler: 'CacheFirst',
        options: { cacheName: 'images', expiration: { maxEntries: 60, maxAgeSeconds: 60 * 60 * 24 * 90 } }
      },
      {
        urlPattern: ({ url, sameOrigin }) => sameOrigin && /\/assets\/examples-[^/]+\.js$/.test(url.pathname),
        handler: 'CacheFirst',
        options: { cacheName: 'examples', expiration: { maxEntries: 32, maxAgeSeconds: 60 * 60 * 24 * 90 } }
      },
      {
        // Stroke data for handwriting practice (pinned version, never changes).
        urlPattern: ({ url }) => url.origin === 'https://cdn.jsdelivr.net' && url.pathname.startsWith('/npm/hanzi-writer-data@'),
        handler: 'CacheFirst',
        options: {
          cacheName: 'strokes',
          expiration: { maxEntries: 400, maxAgeSeconds: 60 * 60 * 24 * 365 },
          cacheableResponse: { statuses: [0, 200] }
        }
      }
    ]
  },
  // Off while developing: a service worker on the dev server caches stale code.
  devOptions: { enabled: false }
})

// Staging builds are called "HHTT Staging" and use a pale red icon set
// (Emily, 2026-12-26; public/icons/pale-2, made by
// scripts/build-icons.mjs) so a staging install is easy to tell apart from
// the red production one on a phone. Production and local dev keep the red
// set. iOS caches Home Screen icons: remove and re-add the app to see a change.
const RED = '/icons/red-2' // what index.html and push-sw.js are written with
const iconDirFor = (mode) => (mode === 'staging' ? '/icons/pale-2' : RED)
const stagingNameFor = (mode) => (mode === 'staging' ? 'HHTT Staging' : '')

// index.html links the red favicon and apple-touch-icon, and public/push-sw.js
// names the red icon for daily-word notifications; point them at the stage's
// set. push-sw.js is copied from public/ untouched, so it is rewritten in the
// output, before the service worker is generated (order 'pre'), so its
// precache revision matches what is served.
const stageIcons = (iconDir, stagingName) => {
  let outDir
  return {
    name: 'stage-icons',
    configResolved: (config) => { outDir = resolve(config.root, config.build.outDir) },
    transformIndexHtml: (html) => {
      const out = html.replaceAll(`href="${RED}/`, `href="${iconDir}/`)
      // The tab title, and the name iOS suggests for the Home Screen.
      return stagingName
        ? out.replace('<title>Haohaotiantian</title>', `<title>${stagingName}</title>\n    <meta name="apple-mobile-web-app-title" content="${stagingName}" />`)
        : out
    },
    closeBundle: {
      order: 'pre',
      handler() {
        if (iconDir === RED) return
        const file = resolve(outDir, 'push-sw.js')
        const src = readFileSync(file, 'utf8')
        const out = src.replaceAll(`'${RED}/`, `'${iconDir}/`)
        if (out === src) throw new Error('stage-icons: no icon paths found in push-sw.js')
        writeFileSync(file, out)
      }
    }
  }
}

export default defineConfig(({ mode }) => ({
  plugins: [vue(), pwa(iconDirFor(mode), stagingNameFor(mode)), stageIcons(iconDirFor(mode), stagingNameFor(mode))],
  // amazon-cognito-identity-js pulls in the `buffer` package, which expects
  // Node's `global`. Webpack shimmed that automatically, so the Vue 2 app never
  // needed this; Vite does not, and without it the SDK throws
  // "ReferenceError: global is not defined" at import time and the app renders
  // a blank page.
  define: {
    global: 'globalThis'
  },
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  build: {
    outDir: 'dist',
    // Source maps are not emitted: the Vue 2 build ships 52 .map files to the
    // prod bucket, which publishes the whole frontend source. No reason to
    // repeat that here.
    sourcemap: false,
    rollupOptions: {
      output: {
        // Fonts are large and immutable; keeping them on a stable path with
        // hashed filenames lets them cache indefinitely.
        assetFileNames: (info) => {
          if (/\.(woff2?|ttf)$/.test(info.name ?? '')) {
            return 'fonts/[name]-[hash][extname]'
          }
          return 'assets/[name]-[hash][extname]'
        }
      }
    }
  },
  server: {
    port: 5173
  },
  test: {
    environment: 'jsdom',
    include: ['tests/unit/**/*.test.js'],
    restoreMocks: true
  }
}))

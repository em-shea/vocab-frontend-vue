// Keeping the installed app on the latest version.
//
// The service worker installs a new version in the background and takes over
// straight away (registerType 'autoUpdate' in vite.config.js), but the page
// already open keeps running the old code until it reloads. An iPhone almost
// never reloads an app added to the Home Screen: reopening it resumes the same
// page. So testers saw the old version for days, however often they "opened" it
// (Emily, 2026-12-03).
//
// Two things fix that:
//  - registering through vite-plugin-pwa's helper, which says when a new version
//    has taken over (the plain registerSW.js it injected did not). The page then
//    reloads the next time the reader goes to another screen, not at once: it
//    used to reload under their finger, and could lose a half-written sentence
//    (Emily, 2026-12-29);
//  - asking for an update each time the app comes back to the screen, and
//    hourly while it stays open, since a resumed app otherwise never looks.
import { registerSW } from 'virtual:pwa-register'

const HOURLY = 60 * 60 * 1000

let newVersion = false

/** Once a new version is ready, the next move to another screen loads it. */
export function reloadOnNextScreen (router, load = (path) => (path ? window.location.assign(path) : window.location.reload())) {
  router.afterEach((to, from, failure) => {
    // Not to home: the installed app opens home as the profile (router/index.js),
    // so reloading there would lead away from it. The next screen will do.
    if (newVersion && !failure && to.path !== from.path && to.path !== '/') load()
  })
  // A screen the old version hadn't opened yet may be gone from the server.
  router.onError((_error, to) => { if (newVersion) load(to.fullPath) })
}

export function keepAppUpdated () {
  if (typeof window === 'undefined' || !('serviceWorker' in navigator)) return
  registerSW({
    immediate: true,
    onNeedReload () { newVersion = true },
    onRegisteredSW (_url, registration) {
      if (!registration) return
      const check = () => {
        if (navigator.onLine === false) return
        registration.update().catch(() => {})
      }
      document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'visible') check()
      })
      setInterval(check, HOURLY)
    }
  })
}

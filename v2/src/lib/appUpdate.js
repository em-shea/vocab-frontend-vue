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
//  - registering through vite-plugin-pwa's helper, which reloads the page once
//    a new version has taken over (the plain registerSW.js it injected did not);
//  - asking for an update each time the app comes back to the screen, and
//    hourly while it stays open, since a resumed app otherwise never looks.
import { registerSW } from 'virtual:pwa-register'

const HOURLY = 60 * 60 * 1000

export function keepAppUpdated () {
  if (typeof window === 'undefined' || !('serviceWorker' in navigator)) return
  registerSW({
    immediate: true,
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

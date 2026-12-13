import { defineStore } from 'pinia'
import i18n, { normalise } from '../locales'
import { api } from '../api/client'
import { normaliseTheme, applyTheme, watchSystemTheme } from '../lib/theme'

// Character set and UI language.
//
// Two separate axes, deliberately: character set is how *study content* renders
// (simplified vs traditional), language is what the *interface* is written in.
// The Vue 2 app kept character set in a hand-rolled store on the root component
// and read it as $root.$data.store.state.characterSet from five files, and it
// reset on every reload. Persisting it here fixes that.
//
// Phase 2 wires `language` to vue-i18n and syncs both to the user record via
// POST /update_user for signed-in users.

const STORAGE_KEY = 'hhtt.preferences'

// The page's lang follows the interface language (Emily, 2026-11-27): in 中文
// mode it is zh-Hans or zh-Hant by character set. Screen readers read with the
// right voice, browsers pick Chinese fonts, and tokens.css enlarges the small
// type sizes under :lang(zh) so short Chinese labels stay readable.
function applyDocumentLang (state) {
  if (typeof document === 'undefined') return
  document.documentElement.lang = state.language === 'cn'
    ? (state.characterSet === 'traditional' ? 'zh-Hant' : 'zh-Hans')
    : 'en'
}

function load () {
  try {
    return JSON.parse(window.localStorage.getItem(STORAGE_KEY)) ?? {}
  } catch {
    return {}
  }
}

// Set by a ?lang=…&keep=1 link until the account has been updated.
const KEEP_KEY = 'hhtt.keepLanguage'

export const usePreferencesStore = defineStore('preferences', {
  state: () => {
    const saved = load()
    return {
      characterSet: saved.characterSet === 'traditional' ? 'traditional' : 'simplified',
      language: normalise(saved.language),
      // 'system' | 'light' | 'dark'. Device-only: not synced to the account,
      // since a phone and a laptop can sensibly differ.
      theme: normaliseTheme(saved.theme),
      // Set once the user record loads; until then preference changes stay local.
      signedIn: false
    }
  },

  getters: {
    isTraditional: (state) => state.characterSet === 'traditional',
    /** Picks the right field off a word record for the current character set. */
    renderWord: (state) => (word) =>
      state.characterSet === 'traditional' ? word?.traditional : word?.simplified
  },

  actions: {
    setCharacterSet (value, { sync = true } = {}) {
      this.characterSet = value === 'traditional' ? 'traditional' : 'simplified'
      applyDocumentLang(this)
      this.persist()
      if (sync) this.syncToAccount()
    },

    setLanguage (value, { sync = true } = {}) {
      this.language = normalise(value)
      // The store is the single source of truth; vue-i18n follows it rather than
      // holding a second copy that could drift.
      i18n.global.locale.value = this.language
      applyDocumentLang(this)
      this.persist()
      if (sync) this.syncToAccount()
    },

    setTheme (value) {
      this.theme = normaliseTheme(value)
      applyTheme(this.theme)
      this.persist()
    },

    toggleLanguage () {
      this.setLanguage(this.language === 'cn' ? 'en' : 'cn')
    },

    /** Applies the stored values on boot, before anything renders. */
    hydrate () {
      i18n.global.locale.value = this.language
      applyDocumentLang(this)
      applyTheme(this.theme)
      watchSystemTheme(() => this.theme)
    },

    /** Applies ?char= / ?lang= from a shared or emailed link. With ?keep=1
     *  (the "Switch to English" link in 中文 emails, 2026-12-11) the language
     *  is also saved to the account, now or right after signing in, so the
     *  emails change too. */
    applyFromQuery (query = {}) {
      if (query.char) this.setCharacterSet(query.char, { sync: false })
      if (query.lang) {
        this.setLanguage(query.lang, { sync: false })
        if (query.keep) {
          try { localStorage.setItem(KEEP_KEY, normalise(query.lang)) } catch {}
          this.syncToAccount()
        }
      }
    },

    /** Both preferences as the API expects them. */
    accountPayload () {
      return {
        character_set_preference: this.characterSet,
        language_preference: this.language
      }
    },

    /**
     * Mirror the choice onto the user record so it follows them to another
     * device. Signed-out visitors keep localStorage only; a failure here must
     * not disturb the interface, which has already switched.
     */
    async syncToAccount () {
      if (!this.signedIn) return
      try {
        await api.updateUser(this.accountPayload())
      } catch (err) {
        console.warn('Could not save preferences to your account.', err)
      }
    },

    /** Adopt whatever the signed-in user's record holds. */
    adoptFromUser (user) {
      if (!user) return
      this.signedIn = true
      // A language chosen from an email link wins over the account's, once.
      let kept = null
      try { kept = localStorage.getItem(KEEP_KEY); localStorage.removeItem(KEEP_KEY) } catch {}
      if (kept) {
        this.setLanguage(kept, { sync: false })
        this.syncToAccount()
        user = { ...user, language_preference: kept, 'Language preference': kept }
      }
      if (user['Character set preference'] || user.character_set_preference) {
        this.setCharacterSet(
          user['Character set preference'] ?? user.character_set_preference,
          { sync: false }
        )
      }
      if (user['Language preference'] || user.language_preference) {
        this.setLanguage(
          user['Language preference'] ?? user.language_preference,
          { sync: false }
        )
      }
    },

    persist () {
      window.localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ characterSet: this.characterSet, language: this.language, theme: this.theme })
      )
    }
  }
})

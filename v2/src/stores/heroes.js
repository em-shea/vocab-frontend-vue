import { defineStore } from 'pinia'
import { api } from '../api/client'

// The signed-in learner's heroes (GET /heroes). Shared by the inbox count in
// the header, the progress bar, the inbox, the reveal and the collection.
// Every screen treats heroes as extra: while they are off for this account, or
// if the request fails, `enabled` is false and nothing about them shows.
export const useHeroesStore = defineStore('heroes', {
  state: () => ({ body: null, status: 'idle' }), // idle | loading | ready | error
  getters: {
    enabled: (state) => state.body?.enabled === true,
    unopened: (state) => (state.body?.enabled ? state.body.unopened ?? 0 : 0)
  },
  actions: {
    /** Loads again; also called after practice is saved, which can bring a hero. */
    async load () {
      if (this.status !== 'ready') this.status = 'loading'
      try {
        const { data } = await api.heroes()
        this.body = data?.data ?? null
        this.status = 'ready'
      } catch {
        // Keep what was already showing if a refresh fails.
        this.status = this.body ? 'ready' : 'error'
      }
    },
    /** This hero has been revealed. Shown at once; the account catches up. */
    async open (id) {
      const mine = this.body?.heroes?.find((h) => h.hero === id)
      if (mine && !mine.opened) {
        mine.opened = true
        this.body.unopened = Math.max(0, (this.body.unopened ?? 1) - 1)
      }
      try {
        const { data } = await api.openHero(id)
        if (data?.data) this.body = data.data
      } catch { /* stays unopened on the account, so the reveal waits in the inbox */ }
    },
    clear () { this.$reset() }
  }
})

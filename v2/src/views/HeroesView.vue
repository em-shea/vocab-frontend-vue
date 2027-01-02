<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import PageShell from '../components/PageShell.vue'
import LoadingState from '../components/LoadingState.vue'
import AppButton from '../components/AppButton.vue'
import HeroCard from '../components/HeroCard.vue'
import HeroMini from '../components/heroes/HeroMini.vue'
import HeroWaiting from '../components/heroes/HeroWaiting.vue'
import HeroProgress from '../components/heroes/HeroProgress.vue'
import BadgeSeal from '../components/BadgeSeal.vue'
import ToggleHeading from '../components/ToggleHeading.vue'
import { allBadges } from '../lib/badges'
import { api } from '../api/client'
import { useHeroesStore } from '../stores/heroes'
import { getSession } from '../api/session'
import { signInRoute } from '../lib/signInReturn'
import { arrivals, canReplay } from '../lib/heroes'
import { wikiUrl } from '../lib/waterMargin'

// The collection: every hero who has joined and been revealed, newest first,
// after any still waiting to be met, face down in the order they arrived.
// A card opens at full size over the page, the hero plays their battle move once
// (Emily, 2026-12-31), and it turns over. The open card is in
// the address (?hero=lin-chong), so Back closes it and the inbox can link to it.
const { t, locale } = useI18n()
const route = useRoute()
const router = useRouter()
const heroes = useHeroesStore()

onMounted(async () => {
  if (!(await getSession())) return router.replace(signInRoute(route.fullPath))
  heroes.load()
  loadBadges()
})

// Every badge earned (moved here from the settings page, 2027-01-01). Left out if
// GET /progress fails: the heroes are what the page is for.
// Closed until asked for (Emily, 2027-01-01): the heroes come first.
const badges = ref([])
const badgesOpen = ref(false)
async function loadBadges () {
  try {
    const { data } = await api.progress()
    badges.value = allBadges((data?.data ?? data)?.badges ?? [])
  } catch { /* no badges row */ }
}

const joined = computed(() => arrivals(heroes.body).filter((h) => h.opened).reverse())
const waiting = computed(() => arrivals(heroes.body).filter((h) => !h.opened))
const current = computed(() => joined.value.find((h) => h.id === route.query.hero) ?? null)

const dialog = ref(null)
watch(current, async (hero) => {
  await nextTick()
  if (hero && !dialog.value?.open) dialog.value?.showModal?.()
  else if (!hero && dialog.value?.open) dialog.value.close()
}, { immediate: true, flush: 'post' })

const { hero: _drop, ...rest } = route.query
let opened = false // opened from this page, so closing can step back
function open (id) {
  opened = true
  router.push({ query: { ...route.query, hero: id } })
}
function close () {
  if (!route.query.hero) return
  if (opened) { opened = false; router.back() } else router.replace({ query: rest })
}
const name = (hero) => (locale.value === 'cn' ? hero.name : hero.nameEn)
</script>

<template>
  <PageShell width="wide" back>
    <header class="heroes__head">
      <h1 class="heroes__title">{{ t('heroesTitle') }}</h1>
      <i18n-t keypath="heroesIntro" tag="p" scope="global">
        <template #title><a class="heroes__link" :href="wikiUrl(locale)">{{ t('bandStoryTitle') }}</a></template>
      </i18n-t>
      <p>{{ t('heroesHow') }}</p>
    </header>
    <LoadingState v-if="heroes.status === 'idle' || heroes.status === 'loading'" :label="t('heroesLoading')" />
    <div v-else-if="heroes.status === 'error'" class="heroes__state" role="alert">
      <p>{{ t('heroesError') }}</p>
      <AppButton @click="heroes.load()">{{ t('profileRetry') }}</AppButton>
    </div>
    <template v-else>
      <HeroProgress class="heroes__next" />
      <section v-if="badges.length" class="heroes__badges" aria-labelledby="badges-title">
        <ToggleHeading id="badges-title" v-model="badgesOpen">{{ t('heroesBadges', { n: badges.length }) }}</ToggleHeading>
        <ul v-if="badgesOpen" class="heroes__badgelist">
          <li v-for="id in badges" :key="id"><BadgeSeal :id="id" /></li>
        </ul>
      </section>
      <section v-if="heroes.enabled" class="heroes__joined" aria-labelledby="joined-title">
        <h2 id="joined-title" class="heroes__count">{{ t('heroesCount', { n: joined.length, total: 108 }) }}</h2>
        <ul v-if="joined.length || waiting.length" class="heroes__grid">
          <li v-for="h in waiting" :key="h.id"><HeroWaiting :n="h.n" /></li>
          <li v-for="h in joined" :key="h.id"><HeroMini :hero="h.hero" @open="open(h.id)" /></li>
        </ul>
      </section>
    </template>

    <!-- A native modal: Escape, the close button and the backdrop close it. -->
    <dialog ref="dialog" class="big" :aria-label="current ? name(current.hero) : t('heroesTitle')" @close="close" @click="(e) => e.target === dialog && dialog.close()">
      <!-- Focus starts on the card as a whole, not its first underlined word. -->
      <div v-if="current" class="big__body" tabindex="-1" autofocus>
        <HeroCard :key="current.id" :hero="current.hero" variant="full-art" entrance flippable :reading="locale === 'cn' ? 'immersive' : 'guided'" />
        <AppButton shape="sm" variant="primary" @click="dialog.close()">{{ t('heroCardClose') }}</AppButton>
        <AppButton v-if="canReplay" as="RouterLink" shape="sm" variant="quiet" class="big__replay" :to="{ name: 'new-hero', params: { n: current.n }, query: { replay: 1 } }">Replay reveal (staging)</AppButton>
      </div>
    </dialog>
  </PageShell>
</template>

<style scoped>
.heroes__head { display: flex; flex-direction: column; gap: var(--s-3); max-width: 40rem; }
.heroes__title { font-size: var(--t-2xl); }
.heroes__link { color: inherit; text-decoration: underline; text-underline-offset: 3px; }
.heroes__state { display: flex; flex-direction: column; align-items: flex-start; gap: var(--s-4); }
.heroes__next { max-width: 34rem; }
.heroes__joined { display: flex; flex-direction: column; gap: var(--s-6); margin-top: var(--s-4); }
.heroes__badges { display: flex; flex-direction: column; gap: var(--s-2); margin-bottom: calc(-1 * var(--s-4)); }
.heroes__badgelist { display: flex; flex-wrap: wrap; gap: var(--s-4) 0; margin: 0 0 0 calc(-1 * var(--s-3)); padding: 0; list-style: none; }
.heroes__badgelist li:first-child :deep(.badge__why) { left: var(--s-3); transform: none; }
.heroes__count { font-size: var(--t-lead); }
.heroes__grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--s-4); margin: 0; padding: 0; list-style: none; }
@media (min-width: 720px) { .heroes__grid { grid-template-columns: repeat(auto-fill, minmax(12.5rem, 1fr)); gap: var(--s-6); } }
.big { width: 100%; max-width: 100%; max-height: 100%; height: 100%; margin: 0; padding: 0; overflow-y: auto; background: none; border: 0; }
.big::backdrop { background: rgb(15 18 34 / 0.86); }
.big[open] { display: grid; place-items: center; }
.big__body:focus { outline: none; }
.big__body { display: flex; flex-direction: column; align-items: center; gap: var(--s-6); width: min(320px, calc(100vw - 2rem)); padding: var(--s-6) 0; }
.big__body .big__replay { color: #1B2140; background-color: #FAF5EA; border-color: #1B2140; }
</style>

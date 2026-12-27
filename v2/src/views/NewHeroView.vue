<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import PageShell from '../components/PageShell.vue'
import LoadingState from '../components/LoadingState.vue'
import AppButton from '../components/AppButton.vue'
import HeroCard from '../components/HeroCard.vue'
import { useHeroesStore } from '../stores/heroes'
import { getSession } from '../api/session'
import { signInRoute } from '../lib/signInReturn'
import { arrivals, canReplay } from '../lib/heroes'

// A new hero's reveal: the card turns over, then the hero, then the words. The
// address holds the hero's number in order of arrival, not the name. It counts
// as opened once the reveal has finished, so leaving midway keeps it waiting.
// ?turn=1 turns the card over by itself, for people who already tapped Reveal in
// the gallery or "Reveal next hero"; from the inbox they tap the card.
// ?replay=1 (staging only) plays it again for a hero already opened, and
// changes nothing on the account.
const { t, locale } = useI18n()
const route = useRoute()
const router = useRouter()
const heroes = useHeroesStore()

const shown = ref(null) // stays put once opened
const revealed = ref(false)
const plays = ref(0)
const replay = computed(() => canReplay && Boolean(route.query.replay))
const waiting = computed(() => arrivals(heroes.body).filter((h) => !h.opened && h.id !== shown.value?.id))

function pick () {
  if (heroes.status !== 'ready') return
  const mine = arrivals(heroes.body).find((h) => h.n === Number(route.params.n))
  if (shown.value && shown.value.id === mine?.id) return
  if (!mine) return router.replace({ name: 'inbox' })
  if (mine.opened && !replay.value) return router.replace({ name: 'heroes', query: { hero: mine.id } })
  revealed.value = false
  shown.value = mine
}
onMounted(async () => {
  if (!(await getSession())) return router.replace(signInRoute(route.fullPath))
  await heroes.load()
  pick()
})
watch(() => route.params.n, pick)

function done () {
  if (revealed.value) return
  revealed.value = true
  if (!replay.value) heroes.open(shown.value.id)
}
function again () {
  revealed.value = false
  plays.value++
}
// Back skips the reveals already seen (Emily, 2026-12-27). The next hero takes
// this one's place in the history, and Return to gallery steps back when the
// gallery is where they came from, so the gallery isn't there twice.
function toGallery (event) {
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
  if (window.history.state?.back !== router.resolve({ name: 'heroes' }).fullPath) return
  event.preventDefault()
  router.back()
}
const name = computed(() => (shown.value ? (locale.value === 'cn' ? shown.value.hero.name : shown.value.hero.nameEn) : ''))
</script>

<template>
  <PageShell back>
    <div v-if="shown" class="new">
      <h1 class="new__title" aria-live="polite">{{ revealed ? t('newHeroJoined', { name }) : t('inboxNewHero') }}</h1>
      <div class="new__card">
        <HeroCard :key="`${shown.id}-${plays}`" :hero="shown.hero" variant="full-art" reveal flippable :auto-turn="Boolean(route.query.turn)"
          :reading="locale === 'cn' ? 'immersive' : 'guided'" @revealed="done" />
      </div>
      <!-- Held open while the reveal plays, so the page doesn't jump. -->
      <div class="new__go" :class="{ 'new__go--ready': revealed }" :inert="!revealed">
        <AppButton as="RouterLink" shape="sm" :variant="waiting.length ? 'quiet' : 'primary'" :to="{ name: 'heroes' }" replace @click.capture="toGallery">{{ t('newHeroCollection') }}</AppButton>
        <AppButton v-if="waiting.length" as="RouterLink" shape="sm" variant="solid" :to="{ name: 'new-hero', params: { n: waiting[0].n }, query: { turn: 1 } }" replace>{{ waiting.length > 1 ? t('newHeroNextCount', { n: waiting.length }) : t('newHeroNext') }}</AppButton>
        <AppButton v-if="replay" shape="sm" variant="solid" @click="again">Replay again (staging)</AppButton>
      </div>
    </div>
    <template v-else-if="heroes.status === 'error'">
      <h1 class="new__title">{{ t('inboxTitle') }}</h1>
      <p role="alert">{{ t('inboxError') }}</p>
    </template>
    <LoadingState v-else :label="t('inboxLoading')" />
  </PageShell>
</template>

<style scoped>
.new { display: flex; flex-direction: column; align-items: center; gap: var(--s-6); }
.new__title { font-size: var(--t-2xl); text-align: center; }
.new__card { width: 100%; max-width: 320px; }
.new__go { display: flex; flex-wrap: wrap; justify-content: center; gap: var(--s-4); visibility: hidden; opacity: 0; transition: opacity 300ms; }
.new__go--ready { visibility: visible; opacity: 1; }
</style>

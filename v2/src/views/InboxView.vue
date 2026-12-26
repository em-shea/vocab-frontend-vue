<script setup>
import { computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import PageShell from '../components/PageShell.vue'
import LoadingState from '../components/LoadingState.vue'
import AppButton from '../components/AppButton.vue'
import HeroSprite from '../components/heroes/HeroSprite.vue'
import { useHeroesStore } from '../stores/heroes'
import { getSession } from '../api/session'
import { signInRoute } from '../lib/signInReturn'
import { arrivals } from '../lib/heroes'

// The inbox (Emily, 2026-12-26): a new hero waits here to be revealed. Only
// heroes for now; badges and announcements could come later.
const { t, locale } = useI18n()
const route = useRoute()
const router = useRouter()
const heroes = useHeroesStore()

onMounted(async () => {
  if (!(await getSession())) return router.replace(signInRoute(route.fullPath))
  heroes.load()
})

// Newest first, with the ones still to open on top.
const messages = computed(() => arrivals(heroes.body).reverse().sort((a, b) => Number(a.opened) - Number(b.opened)))
const day = (iso) => new Intl.DateTimeFormat(locale.value === 'cn' ? 'zh-CN' : 'en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }).format(new Date(`${iso}T00:00:00Z`))
const name = (hero) => (locale.value === 'cn' ? hero.name : hero.nameEn)
</script>

<template>
  <PageShell back>
    <h1 class="inbox__title">{{ t('inboxTitle') }}</h1>
    <LoadingState v-if="heroes.status === 'idle' || heroes.status === 'loading'" :label="t('inboxLoading')" />
    <div v-else-if="heroes.status === 'error'" class="inbox__state" role="alert">
      <p>{{ t('inboxError') }}</p>
      <AppButton @click="heroes.load()">{{ t('profileRetry') }}</AppButton>
    </div>
    <p v-else-if="!messages.length" class="inbox__empty">{{ t('inboxEmpty') }}</p>
    <ul v-else class="inbox__list">
      <li v-for="m in messages" :key="m.id">
        <RouterLink v-if="!m.opened" class="msg msg--new" :to="{ name: 'new-hero', params: { n: m.n } }">
          <!-- The silhouette stands on the side away from the face in the print. -->
          <span class="msg__art" :class="{ 'msg__art--right': m.hero.teaserSide === 'right' }" aria-hidden="true">
            <img :src="m.hero.teaser" alt="">
            <HeroSprite :hero="m.hero" :scale="3" silhouette />
          </span>
          <span class="msg__text">
            <span class="msg__title">{{ t('inboxNewHero') }}</span>
            <span>{{ t('inboxNewHeroBody') }}</span>
          </span>
          <span class="msg__when">{{ day(m.earnedOn) }}</span>
        </RouterLink>
        <RouterLink v-else class="msg" :to="{ name: 'heroes', query: { hero: m.id } }">
          <span class="msg__text"><span>{{ t('inboxJoined', { name: name(m.hero) }) }}</span></span>
          <span class="msg__when">{{ day(m.earnedOn) }}</span>
        </RouterLink>
      </li>
    </ul>
  </PageShell>
</template>

<style scoped>
.inbox__title { font-size: var(--t-2xl); }
.inbox__state { display: flex; flex-direction: column; align-items: flex-start; gap: var(--s-4); }
.inbox__list { display: flex; flex-direction: column; gap: var(--s-4); margin: 0; padding: 0; list-style: none; }
.msg {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: baseline;
  gap: var(--s-4);
  padding: var(--s-4);
  color: var(--c-body);
  text-decoration: none;
  border: var(--bw-rule) solid var(--c-ink);
}
.msg--new { padding: 0 0 var(--s-4); background-color: var(--c-panel); border-width: var(--bw-heavy); box-shadow: var(--shadow-hard); }
.msg--new .msg__text { padding-left: var(--s-4); }
.msg--new .msg__when { padding-right: var(--s-4); }
.msg__art { position: relative; grid-column: 1 / -1; display: flex; justify-content: flex-start; align-items: flex-end; height: 11rem; overflow: hidden; border-bottom: var(--bw-heavy) solid var(--c-ink); }
.msg__art img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 50% 30%; }
.msg__art--right { justify-content: flex-end; }
.msg__art .hs { position: relative; }
.msg__text { display: flex; flex-direction: column; gap: var(--s-1); min-width: 0; }
.msg__title { font-size: var(--t-lead); font-weight: var(--w-bold, 700); color: var(--c-ink); }
.msg__when { font-size: var(--t-base); color: var(--c-muted); white-space: nowrap; }
</style>

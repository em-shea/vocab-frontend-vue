<script setup>
import { computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import PageShell from '../components/PageShell.vue'
import LoadingState from '../components/LoadingState.vue'
import AppButton from '../components/AppButton.vue'
import wavesPrint from '../assets/prints/patterns/waves.jpg'
import { useHeroesStore } from '../stores/heroes'
import { getSession } from '../api/session'
import { signInRoute } from '../lib/signInReturn'
import { arrivals } from '../lib/heroes'

// The inbox (Emily, 2026-12-26): a new hero waits here to be revealed. Only
// heroes for now; badges and announcements could come later. One still to open
// is a red box like the notifications prompt, giving nothing away.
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
          <span class="msg__print" :style="{ backgroundImage: `url(${wavesPrint})` }" aria-hidden="true" />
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
.msg--new {
  position: relative;
  isolation: isolate;
  overflow: hidden;
  padding: var(--s-6);
  color: var(--c-on-red);
  /* Same red box as the notifications prompt (PushPrompt.vue). */
  background-color: var(--c-red-solid);
  border-width: var(--bw-heavy);
  box-shadow: var(--shadow-hard);
}
.msg__print {
  position: absolute;
  inset: 0;
  z-index: -1;
  background-repeat: repeat;
  background-size: 9rem auto;
  filter: grayscale(1) contrast(1.2);
  mix-blend-mode: multiply;
  opacity: 0.18;
}
.msg__text { display: flex; flex-direction: column; gap: var(--s-1); min-width: 0; }
.msg__title { font-family: var(--f-display); font-size: var(--t-lg); font-weight: var(--w-heavy); line-height: var(--lh-tight); }
.msg__when { font-size: var(--t-base); color: var(--c-muted); white-space: nowrap; }
.msg--new .msg__when { color: inherit; }
</style>

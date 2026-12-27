<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppPanel from '../AppPanel.vue'
import SubscribeForm from '../SubscribeForm.vue'
import { useAuthStore } from '../../stores/auth'
import SectionHead from '../SectionHead.vue'
import { HEROES_INVITE } from '../../featureFlags'
import printSingle from '../../assets/prints/heroes-band.jpg'

// The dark band at the foot of the page, with the second subscribe form below
// it on the paper ground. It says what Water Margin is and invites people to
// collect the heroes (Emily's words, 2026-12-27). On the live site it only says
// the heroes are coming, until they are on there (HEROES_INVITE).
defineProps({ heroes: { type: Boolean, default: false } })
const { t, locale } = useI18n()
const wiki = computed(() => locale.value === 'cn'
  ? 'https://zh.wikipedia.org/wiki/%E6%B0%B4%E6%BB%B8%E4%BC%A0'
  : 'https://en.wikipedia.org/wiki/Water_Margin')
// Signed in: no second subscribe form (Emily, 2026-12-11), and no "Sign up".
const auth = useAuthStore()

// "Sign up" leads to the form right below, ready to type in.
const form = ref(null)
function toForm () {
  const smooth = !window.matchMedia('(prefers-reduced-motion: reduce)').matches
  form.value.querySelector('input[type="email"]')?.focus({ preventScroll: true })
  form.value.scrollIntoView({ behavior: smooth ? 'smooth' : 'instant', block: 'center' })
}
</script>

<template>
  <section class="stack">
    <!-- Like the profile name card: the print fills the whole band, faint under
         a navy wash (Emily, 2026-11-24). -->
    <AppPanel band class="oath">
      <img class="oath__print" :src="printSingle" alt="" aria-hidden="true" />
      <template v-if="heroes || HEROES_INVITE">
        <h2 class="oath__headline">{{ t('bandHeadline') }}</h2>
        <i18n-t keypath="bandStory" tag="p" class="oath__body" scope="global">
          <template #title><a class="oath__link" :href="wiki">{{ t('bandStoryTitle') }}</a></template>
        </i18n-t>
        <p class="oath__body">{{ t('bandPractice') }}<template v-if="!auth.signedIn">{{ locale === 'cn' ? '' : ' ' }}<i18n-t keypath="bandSignUp" tag="span" scope="global"><template #link><a class="oath__link" href="#sign-up" @click.prevent="toForm">{{ t('bandSignUpLink') }}</a></template></i18n-t></template></p>
      </template>
      <h2 v-else class="oath__headline">{{ t('previewHeadline') }}</h2>
    </AppPanel>
    <div v-if="!auth.signedIn" id="sign-up" ref="form" class="signup">
      <SectionHead :title="t('closingSubscribeHeadline')" />
      <SubscribeForm variant="light" id-prefix="closing" />
    </div>
  </section>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: var(--s-12); }
.oath {
  position: relative;
  isolation: isolate;
  overflow: hidden;
  gap: var(--s-6);
  min-height: 16rem;
  justify-content: center;
}
.oath__print {
  position: absolute;
  inset: 0;
  z-index: -2;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: 60% 22%;
}
/* Darker where the headline sits, more of the print on the right. */
.oath::before {
  content: '';
  position: absolute;
  inset: 0;
  z-index: -1;
  background: linear-gradient(90deg, rgb(27 33 64 / 0.94) 0%, rgb(27 33 64 / 0.82) 50%, rgb(27 33 64 / 0.55) 100%);
}
.oath > :not(.oath__print) { max-width: 36rem; }
.oath__headline { font-size: var(--t-2xl); color: var(--c-on-dark); }
.oath__body { color: var(--c-on-dark); opacity: 0.85; }
.oath__link { color: inherit; text-decoration: underline; text-underline-offset: 3px; }
.signup { display: flex; flex-direction: column; gap: var(--s-6); }

/* On a phone the text runs across the band, so the wash is even and the print
   is zoomed in on the hero. */
@media (max-width: 719px) {
  .oath::before { background: rgb(27 33 64 / 0.86); }
  .oath__print { transform: scale(1.6); transform-origin: 60% 25%; }
}
@media (min-width: 720px) {
  .oath { min-height: 20rem; }
}
</style>

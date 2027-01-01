import { createRouter, createWebHistory, START_LOCATION } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import { SENTENCES_ENABLED, WRITING_ENABLED } from '../featureFlags'
import { currentUser } from '../api/session'
import { standalone } from '../lib/install'

// Routes are ported from the Vue 2 app one at a time in Phase 4. What is still
// outstanding is listed in ./legacy.js, and a test holds this file to it.
export const routes = [
  {
    path: '/',
    name: 'home',
    component: HomeView
  },
  {
    path: '/quiz',
    name: 'quiz',
    component: () => import('../views/QuizView.vue')
  },
  {
    path: '/review',
    name: 'review',
    component: () => import('../views/ReviewView.vue')
  },
  {
    // The old site sent /history to /review. Daily emails from before that
    // change still link here, so the redirect has to outlive the old app.
    path: '/history',
    redirect: (to) => ({ name: 'review', query: to.query })
  },
  {
    path: '/signin',
    name: 'signin',
    component: () => import('../views/SignInView.vue')
  },
  {
    // The emailed sign-in link points here with ?code=…; see VerificationView.
    path: '/verification',
    name: 'verification',
    component: () => import('../views/VerificationView.vue')
  },
  {
    path: '/profile',
    name: 'profile',
    component: () => import('../views/ProfileView.vue')
  },
  {
    path: '/feedback',
    name: 'feedback',
    component: () => import('../views/FeedbackView.vue')
  },
  {
    path: '/settings',
    name: 'settings',
    component: () => import('../views/SettingsView.vue')
  },
  // Profile settings and Manage lists became one page (2027-01-01). Emails link to
  // both, one as /profile-settings#news, so the #section is kept.
  { path: '/profile-settings', redirect: (to) => ({ name: 'settings', query: to.query, hash: to.hash }) },
  { path: '/manage-lists', redirect: (to) => ({ name: 'settings', query: to.query, hash: '#lists' }) },
  {
    // The old site's /my-quizzes was an unfinished stub. Quiz history now
    // lives on the profile, so the path goes there, keeping ?lang= and ?char=.
    path: '/my-quizzes',
    redirect: (to) => ({ name: 'profile', query: to.query })
  },
  {
    // The tokens and primitives page, kept for design review.
    path: '/styleguide',
    name: 'styleguide',
    component: () => import('../views/StyleguideView.vue')
  },
  // --- heroes (Emily, 2026-12-26): signed in only ---
  { path: '/inbox', name: 'inbox', component: () => import('../views/InboxView.vue') },
  { path: '/new-hero/:n', name: 'new-hero', component: () => import('../views/NewHeroView.vue') },
  { path: '/heroes', name: 'heroes', component: () => import('../views/HeroesView.vue') },
  // The old story page; the home page's navy box says it now (Emily, 2026-12-27).
  { path: '/water-margin', redirect: { name: 'home' } },
  {
    // Internal preview of the collectible hero card in its three layouts.
    path: '/hero-card',
    name: 'hero-card',
    component: () => import('../views/HeroCardLabView.vue')
  },
  {
    // Internal preview of the new-hero reveal on the full-art card.
    path: '/hero-reveal',
    name: 'hero-reveal',
    component: () => import('../views/HeroRevealLabView.vue')
  },
  // --- lists, unsubscribe, subscribed ---
  {
    // Every daily email links here with ?list=…&char=…&email=…; see UnsubscribeView.
    path: '/unsub',
    name: 'unsub',
    component: () => import('../views/UnsubscribeView.vue')
  },
  {
    // Where the subscribe form leads once it has worked.
    path: '/subscribed',
    name: 'subscribed',
    component: () => import('../views/SubscribedView.vue')
  },
  {
    // Practice sentences, held back by SENTENCES_ENABLED as in the old app.
    // Switched off, the path still resolves so old links never 404: it leads
    // to the profile, as the old app's did.
    path: '/sentences',
    name: 'sentences',
    ...(SENTENCES_ENABLED
      ? { component: () => import('../views/SentencesView.vue') }
      : { redirect: (to) => ({ path: '/profile', query: to.query }) })
  },
  {
    // Handwriting practice, behind WRITING_ENABLED like sentences.
    path: '/write',
    name: 'write',
    ...(WRITING_ENABLED
      ? { component: () => import('../views/WriteView.vue') }
      : { redirect: (to) => ({ path: '/profile', query: to.query }) })
  },
  {
    // Everything the site uses that someone else made (linked from the footer).
    path: '/credits',
    name: 'credits',
    component: () => import('../views/CreditsView.vue')
  },
  {
    // Public profile pages were removed when everyone joined the leaderboard
    // (Emily, 2026-12-10); old links land on the leaderboard.
    path: '/u/:handle',
    redirect: { name: 'leaderboard' }
  },
  {
    // This week's ranking of public profiles. No sign-in.
    path: '/leaderboard',
    name: 'leaderboard',
    component: () => import('../views/LeaderboardView.vue')
  }
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior: (to) => (to.hash ? { el: to.hash, behavior: 'smooth' } : { top: 0 })
})

// Signed in, the installed app opens to the profile, not the home page (Emily,
// 2026-12-27). Done here rather than in the manifest's start_url so apps already
// on people's phones get it too. Only the opening screen: in a browser, and for
// links to home inside the app, nothing changes. This reads the sign-in saved on
// the device without waiting for the network, so the app still opens at once;
// the profile sends anyone whose sign-in has expired to sign in.
router.beforeEach((to, from) => {
  if (from !== START_LOCATION || to.name !== 'home' || !standalone()) return
  if (currentUser()) return { name: 'profile', query: to.query, replace: true }
})

export default router

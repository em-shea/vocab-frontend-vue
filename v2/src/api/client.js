import axios from 'axios'
import { getIdToken } from './session'
import { timeZone } from '../lib/timeZone'

// The single place the app talks to the API.
//
// The Vue 2 app made 16 inline axios calls across its views, each rebuilding the
// base URL and auth header by hand, against an axios loaded from a CDN. This
// replaces all of that: axios is a real dependency, the base URL comes from the
// build mode, and authorised calls attach the token in one interceptor.

const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  headers: { 'Content-Type': 'application/json' }
})

// The API Gateway Cognito authorizer expects the raw JWT. It is NOT a Bearer
// token - prefixing it makes every authorised request fail with 401.
client.interceptors.request.use(async (config) => {
  if (config.auth !== false) {
    const token = await getIdToken()
    if (token) {
      config.headers.Authorization = token
    }
  }
  return config
})

// Endpoints, named for what they do rather than where they live, so views never
// hold URL strings.
// Practice saved while running as the installed app. The notifications card
// waits for one (PushPrompt.vue) so it never lands right after the install
// banner (Emily, 2026-12-11).
export const APP_ACTIVITY_KEY = 'hhtt.appActivity'
function inApp () {
  return window.matchMedia?.('(display-mode: standalone)').matches || navigator.standalone === true
}
const noteActivity = (request) => request.then((response) => {
  try { if (inApp()) localStorage.setItem(APP_ACTIVITY_KEY, '1') } catch {}
  return response
})

// Practice counts on the learner's own calendar day, so each save says where
// they are, as does anything about today: a new word shows at midnight there
// (Emily, 2026-12-29).
const here = (payload) => ({ ...payload, time_zone: timeZone() })

export const api = {
  // --- public ---
  sampleVocab: () => client.get('/sample_vocab', { auth: false }),
  reviewWords: ({ listId, dateRange } = {}) =>
    client.get('/review', { auth: false, params: { list_id: listId, date_range: dateRange, tz: timeZone() } }),
  signupToken: () => client.get('/signup_token', { auth: false }),
  signUp: (payload) => client.post('/set_subs', here(payload), { auth: false }),
  unsubscribe: (payload) => client.post('/unsub', payload, { auth: false }),
  leaderboard: () => client.get('/leaderboard', { auth: false }),

  // --- signed in ---
  user: () => client.get('/user'),
  userActivity: () => client.get('/user_activity', { params: { tz: timeZone() } }),
  updateUser: (payload) => client.post('/update_user', payload),
  setPush: (action, subscription) => client.post('/push', { action, subscription }),
  updateLastLogin: (payload) => client.post('/update_login', payload),
  updateSubscriptions: (subscriptions) => client.post('/subscriptions', { subscriptions }),
  quizzes: (dateRange) => client.get('/quizzes', { params: { date_range: dateRange } }),
  saveQuiz: (payload) => noteActivity(client.post('/quizzes', here(payload))),
  sentences: () => client.get('/sentences'),
  saveSentence: (payload) => noteActivity(client.post('/sentences', here(payload))),
  saveWriting: (payload) => noteActivity(client.post('/writing', here(payload))),
  progress: () => client.get('/progress', { params: { tz: timeZone() } }),
  heroes: () => client.get('/heroes', { params: { tz: timeZone() } }),
  openHero: (hero) => client.post('/heroes', { hero }, { params: { tz: timeZone() } }),
  sendFeedback: (message, page) => client.post('/feedback', { message, page })
}

export default client

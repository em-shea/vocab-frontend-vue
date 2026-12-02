<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'

import PageShell from '../components/PageShell.vue'
import AppPanel from '../components/AppPanel.vue'
import AppButton from '../components/AppButton.vue'
import { takeNext } from '../lib/signInReturn'
import { useAuthStore } from '../stores/auth'
import { usePreferencesStore } from '../stores/preferences'

// Step two of passwordless sign-in. Reached two ways:
//
//   - straight from /signin, with no code: "check your email".
//   - from the emailed link, with ?code=…: answer the challenge and move on.
//
// The email also carries a 6-digit code, typed into the box here. That is the
// only way in for the app installed on an iPhone's Home Screen: it keeps its
// own storage, apart from Safari, and emailed links always open in Safari or
// the mail app's browser, where the pending sign-in from the app is not.
//
// The emailed link is https://<site>/verification?code=… and is built by the
// CreateAuthChallenge Lambda, so this path and parameter name are a contract
// with the backend and with every sign-in email already sitting in an inbox.

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const prefs = usePreferencesStore()

// waiting | verifying | invalid | elsewhere | resent | resendError
//   | codeWrong | codeExpired
const status = ref('waiting')
const sentTo = ref(null)
const resending = ref(false)
const typed = ref('')
const checking = ref(false)

// Back to the page the visitor signed in from, or the profile, where sign-in
// has always led.
const afterSignIn = () => takeNext() ?? { name: 'profile' }

onMounted(async () => {
  sentTo.value = auth.pendingEmail()
  const code = typeof route.query.code === 'string' ? route.query.code : null

  if (!code) {
    // Nothing was requested from this browser, so there is nothing to wait for.
    if (!sentTo.value) router.replace({ name: 'signin' })
    return
  }

  status.value = 'verifying'
  try {
    await auth.completeSignIn(code)
    // The account's saved reading settings win over this browser's, exactly as
    // they do when an existing session is restored on load.
    prefs.adoptFromUser(auth.user)
    router.replace(afterSignIn())
  } catch (err) {
    // Opened in a different browser from the one that asked: Cognito cannot
    // match the code to a challenge, and resending from here is impossible
    // because the address is unknown. Say so instead of claiming the link is bad.
    status.value = err?.code === 'NoPendingSignIn' ? 'elsewhere' : 'invalid'
  }
})

// Typing or pasting may bring spaces or a stray character; only digits count.
const typedCode = () => typed.value.replace(/\D/g, '')

async function submitCode () {
  if (checking.value) return
  const code = typedCode()
  if (code.length !== 6) {
    status.value = 'codeWrong'
    return
  }
  checking.value = true
  try {
    await auth.completeSignIn(code)
    prefs.adoptFromUser(auth.user)
    router.replace(afterSignIn())
  } catch (err) {
    // A wrong code keeps the sign-in open for another try (three in all).
    // Anything else means it has expired or run out of tries: a new code is needed.
    status.value = err?.code === 'IncorrectCode' ? 'codeWrong' : 'codeExpired'
    if (status.value === 'codeWrong') typed.value = ''
  } finally {
    checking.value = false
  }
}

async function resend () {
  if (resending.value || !sentTo.value) return
  resending.value = true
  try {
    await auth.requestSignInLink(sentTo.value)
    status.value = 'resent'
    typed.value = ''
  } catch {
    status.value = 'resendError'
  } finally {
    resending.value = false
  }
}
</script>

<template>
  <PageShell>
    <AppPanel>
      <template v-if="status === 'verifying'">
        <h1 class="verify__title">{{ t('verifyChecking') }}</h1>
        <p role="status" aria-live="polite">{{ t('verifyCheckingBody') }}</p>
      </template>

      <template v-else-if="status === 'elsewhere'">
        <h1 class="verify__title">{{ t('verifyElsewhereTitle') }}</h1>
        <p role="alert">{{ t('verifyElsewhereBody') }}</p>
        <AppButton as="RouterLink" :to="{ name: 'signin' }" variant="seal">
          {{ t('verifyStartAgain') }}
        </AppButton>
      </template>

      <template v-else>
        <h1 class="verify__title">{{ t('verifyTitle') }}</h1>
        <p>
          {{ t('verifyBody') }}
          <strong v-if="sentTo" class="verify__email">{{ sentTo }}</strong>
        </p>
        <form v-if="sentTo" class="verify__form" novalidate @submit.prevent="submitCode">
          <label class="label" for="verify-code">{{ t('verifyCodeLabel') }}</label>
          <div class="verify__row">
            <input
              id="verify-code"
              v-model="typed"
              class="verify__input"
              type="text"
              inputmode="numeric"
              autocomplete="one-time-code"
              maxlength="12"
              placeholder="123456"
              :disabled="checking"
              :aria-invalid="status === 'codeWrong' || status === 'codeExpired'"
              aria-describedby="verify-msg"
            />
            <AppButton variant="seal" type="submit" :disabled="checking">
              {{ checking ? t('verifyChecking') : t('verifyCodeSubmit') }}
            </AppButton>
          </div>
        </form>

        <p id="verify-msg" class="verify__msg" :class="{ 'verify__msg--bad': status !== 'resent' }" role="alert">
          <template v-if="status === 'invalid'">{{ t('verifyInvalid') }}</template>
          <template v-else-if="status === 'resent'">{{ t('verifyResent') }}</template>
          <template v-else-if="status === 'resendError'">{{ t('signInError') }}</template>
          <template v-else-if="status === 'codeWrong'">{{ t('verifyCodeWrong') }}</template>
          <template v-else-if="status === 'codeExpired'">{{ t('verifyCodeExpired') }}</template>
        </p>

        <p class="verify__aside">
          {{ t('verifyHelp') }}
          <a href="mailto:help@haohaotiantian.com">help@haohaotiantian.com</a>
        </p>

        <AppButton variant="primary" :disabled="resending" @click="resend">
          {{ resending ? t('signInSending') : t('verifyResend') }}
        </AppButton>
      </template>
    </AppPanel>
  </PageShell>
</template>

<style scoped>
.verify__title { font-size: var(--t-xl); }
.verify__email { color: var(--c-ink); overflow-wrap: anywhere; }
.verify__aside { font-size: var(--t-base); color: var(--c-muted); }
.verify__form { display: flex; flex-direction: column; gap: var(--s-2); }
.verify__row { display: flex; flex-wrap: wrap; gap: var(--s-3); align-items: stretch; }
.verify__input {
  flex: 1 1 10rem;
  min-width: 0;
  padding: var(--s-3);
  font-family: var(--f-ui);
  font-size: var(--t-body-lg);
  letter-spacing: 0.2em;
  color: var(--c-ink);
  background-color: var(--c-raised);
  border: var(--bw-rule) solid var(--c-ink);
  border-radius: var(--r-sm);
}
.verify__msg { font-size: var(--t-base); color: var(--c-seal); font-weight: var(--w-semi); min-height: 1.4em; }
.verify__msg--bad { color: var(--c-red); font-weight: var(--w-body); }
</style>

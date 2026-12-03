<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'

import AppButton from './AppButton.vue'
import { takeNext } from '../lib/signInReturn'
import { useAuthStore } from '../stores/auth'
import { usePreferencesStore } from '../stores/preferences'

// The box for the 6-digit code in the sign-in email. Shown wherever a sign-in
// link has just been sent from this browser: /verification and /subscribed.
//
// It is the only way in for the app installed on an iPhone's Home Screen: that
// app keeps its own storage, apart from Safari, and emailed links always open
// in Safari or the mail app's browser, where the pending sign-in is not.

const { t } = useI18n()
const router = useRouter()
const auth = useAuthStore()
const prefs = usePreferencesStore()

const typed = ref('')
const checking = ref(false)
const status = ref('idle') // idle | wrong | expired

// Typing or pasting may bring spaces or a stray character; only digits count.
const typedCode = () => typed.value.replace(/\D/g, '')

async function submit () {
  if (checking.value) return
  const code = typedCode()
  if (code.length !== 6) {
    status.value = 'wrong'
    return
  }
  checking.value = true
  try {
    await auth.completeSignIn(code)
    // As for the link: the account's saved reading settings win.
    prefs.adoptFromUser(auth.user)
    // Back to the page the visitor signed in from, or the profile.
    router.replace(takeNext() ?? { name: 'profile' })
  } catch (err) {
    // A wrong code keeps the sign-in open for another try (three in all).
    // Anything else means it has expired or run out of tries: a new code is needed.
    status.value = err?.code === 'IncorrectCode' ? 'wrong' : 'expired'
    if (status.value === 'wrong') typed.value = ''
  } finally {
    checking.value = false
  }
}
</script>

<template>
  <form class="code" novalidate @submit.prevent="submit">
    <label class="label" for="signin-code">{{ t('verifyCodeLabel') }}</label>
    <div class="code__row">
      <input
        id="signin-code"
        v-model="typed"
        class="code__input"
        type="text"
        inputmode="numeric"
        autocomplete="one-time-code"
        maxlength="12"
        placeholder="123456"
        :disabled="checking"
        :aria-invalid="status !== 'idle'"
        aria-describedby="signin-code-msg"
      />
      <AppButton variant="seal" type="submit" :disabled="checking">
        {{ checking ? t('verifyChecking') : t('verifyCodeSubmit') }}
      </AppButton>
    </div>
    <p id="signin-code-msg" class="code__msg" role="alert">
      <template v-if="status === 'wrong'">{{ t('verifyCodeWrong') }}</template>
      <template v-else-if="status === 'expired'">{{ t('verifyCodeExpired') }}</template>
    </p>
  </form>
</template>

<style scoped>
.code { display: flex; flex-direction: column; gap: var(--s-2); }
.code__row { display: flex; flex-wrap: wrap; gap: var(--s-3); align-items: stretch; }
.code__input {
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
.code__msg { font-size: var(--t-base); color: var(--c-red); min-height: 1.4em; margin: 0; }
</style>

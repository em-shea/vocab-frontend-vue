<script setup>
import { useI18n } from 'vue-i18n'
import { usePreferencesStore } from '../../stores/preferences'
import { THEMES } from '../../lib/theme'

// Interface language, character set and appearance. At the top of the Settings
// page when signed in, and in the header's small menu when signed out. Each
// choice applies at once; the store also saves it to the account when signed in.
const { t } = useI18n()
const prefs = usePreferencesStore()

const themeLabel = { system: 'themeSystem', light: 'themeLight', dark: 'themeDark' }
</script>

<template>
  <div class="reading">
    <fieldset class="reading__group">
      <legend class="label">{{ t('menuInterface') }}</legend>
      <p class="reading__hint">{{ t('menuInterfaceHint') }}</p>
      <div class="reading__options">
        <button
          type="button"
          class="opt"
          :class="{ 'opt--on': prefs.language === 'en' }"
          :aria-pressed="prefs.language === 'en'"
          @click="prefs.setLanguage('en')"
        >English</button>
        <button
          type="button"
          class="opt"
          :class="{ 'opt--on': prefs.language === 'cn' }"
          :aria-pressed="prefs.language === 'cn'"
          @click="prefs.setLanguage('cn')"
        >中文 <span class="opt__note">{{ t('menuImmersion') }}</span></button>
      </div>
    </fieldset>

    <fieldset class="reading__group">
      <legend class="label">{{ t('menuCharacters') }}</legend>
      <p class="reading__hint">{{ t('menuCharactersHint') }}</p>
      <div class="reading__options">
        <button
          type="button"
          class="opt"
          :class="{ 'opt--on': !prefs.isTraditional }"
          :aria-pressed="!prefs.isTraditional"
          @click="prefs.setCharacterSet('simplified')"
        >{{ t('simplified') }}</button>
        <button
          type="button"
          class="opt"
          :class="{ 'opt--on': prefs.isTraditional }"
          :aria-pressed="prefs.isTraditional"
          @click="prefs.setCharacterSet('traditional')"
        >{{ t('traditional') }}</button>
      </div>
    </fieldset>

    <fieldset class="reading__group">
      <legend class="label">{{ t('menuAppearance') }}</legend>
      <div class="reading__options">
        <button
          v-for="mode in THEMES"
          :key="mode"
          type="button"
          class="opt"
          :class="{ 'opt--on': prefs.theme === mode }"
          :aria-pressed="prefs.theme === mode"
          @click="prefs.setTheme(mode)"
        >{{ t(themeLabel[mode]) }}</button>
      </div>
    </fieldset>
  </div>
</template>

<style scoped>
.reading { display: flex; flex-direction: column; gap: var(--s-4); }
.reading__group { margin: 0; padding: 0; border: 0; }
.reading__hint {
  margin: var(--s-1) 0 var(--s-2);
  font-size: var(--t-sm);
  color: var(--c-muted);
}
.reading__options { display: flex; gap: var(--s-2); }
/* No hint between the label and the buttons (Appearance). */
legend + .reading__options { margin-top: var(--s-2); }

.opt {
  flex: 1 1 auto;
  padding: var(--s-2) var(--s-3);
  background-color: var(--c-panel);
  border: var(--bw-hair) solid var(--c-rule);
  border-radius: var(--r-sm);
  font-family: var(--f-label);
  font-size: var(--t-base);
  color: var(--c-body);
  cursor: pointer;
  text-align: left;
}

.opt--on {
  background-color: var(--c-fill);
  border-color: var(--c-fill);
  color: var(--c-on-fill);
}

.opt__note {
  display: block;
  font-size: var(--t-2xs);
  letter-spacing: var(--ls-label);
  text-transform: uppercase;
  opacity: 0.75;
}
/* Room for the characters beside the name on one line in the small menu. */
@media (max-width: 480px) { .opt { padding-inline: var(--s-2); } }
</style>

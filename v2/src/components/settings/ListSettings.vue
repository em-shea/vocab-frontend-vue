<script setup>
import { useListLabel } from '../../lib/listLabel'
import { ref, computed, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'

import ListRow from '../lists/ListRow.vue'
import { api } from '../../api/client'
import { useAuthStore } from '../../stores/auth'
import { usePreferencesStore } from '../../stores/preferences'
import { catalogue, subscribed, available, adding, removing, subscriptionsPayload, uniqueId } from '../../lib/lists'

// Which lists a subscriber's daily email carries, and in which character set.
//
// A section of the Settings page (it was the Manage lists page until 2027-01-01),
// which loads the account and passes it in. Saves with POST /subscriptions, which
// replaces the whole set. Each change is saved as it is made, and the screen
// changes only once the save has worked.
const props = defineProps({
  user: { type: Object, required: true }
})

const { t } = useI18n()
const listLabel = useListLabel()
const auth = useAuthStore()
const prefs = usePreferencesStore()

const current = ref(subscribed(props.user))
// The lists to add are a tap away, or open when there are none yet: a dozen rows
// would bury Sign out at the foot of the page.
const moreOpen = ref(!current.value.length)
const saving = ref(null) // unique id of the list being saved
const outcome = ref(null) // { kind: 'added' | 'removed' | 'failed', list }
const root = ref(null)

const extra = computed(() => available(catalogue(undefined, prefs.characterSet), current.value))

async function change (list, kind) {
  if (saving.value) return
  const next = kind === 'added' ? adding(current.value, list) : removing(current.value, list)
  saving.value = uniqueId(list)
  outcome.value = null
  try {
    await api.updateSubscriptions(subscriptionsPayload(next))
    current.value = next
    if (auth.user) auth.user = { ...auth.user, subscriptions: next }
    outcome.value = { kind, list }
    saving.value = null
    // The row has moved to the other section; follow it there so keyboard
    // users can carry on (or undo) from where they were.
    await nextTick()
    // Dropped while More lists is closed, it is behind that button.
    ;(root.value?.querySelector(`[data-list="${uniqueId(list)}"] button`) ?? root.value?.querySelector('.lists__toggle'))?.focus()
  } catch {
    outcome.value = { kind: 'failed', list }
  } finally {
    saving.value = null
  }
}

const setName = (list) => t(list.character_set === 'traditional' ? 'listsTraditional' : 'listsSimplified')
const message = computed(() => {
  if (!outcome.value) return ''
  const { kind, list } = outcome.value
  const vars = { list: listLabel(list.list_name) || t('listsUnnamed'), set: setName(list) }
  if (kind === 'added') return t('listsAdded', vars)
  if (kind === 'removed') return t('listsRemoved', vars)
  return t('listsSaveFailed')
})
</script>

<template>
  <div ref="root" class="lists">
    <h2 class="lists__title">{{ t('listsTitle') }}</h2>
    <p class="lists__msg" role="status">{{ outcome?.kind === 'failed' ? '' : message }}</p>
    <p class="lists__msg lists__msg--bad" role="alert">{{ outcome?.kind === 'failed' ? message : '' }}</p>

    <section class="lists__section" aria-labelledby="lists-mine">
      <h3 id="lists-mine" class="lists__heading">{{ t('listsMine') }}</h3>
      <ul v-if="current.length" class="lists__rows">
        <ListRow
          v-for="list in current"
          :key="list.unique_list_id"
          :list="list"
          action="unsubscribe"
          :busy="saving === list.unique_list_id"
          :disabled="Boolean(saving)"
          @act="change($event, 'removed')"
        />
      </ul>
      <p v-else class="lists__empty">{{ t('listsNone') }}</p>
    </section>

    <section v-if="extra.length" class="lists__section" aria-labelledby="lists-more">
      <h3 id="lists-more" class="lists__heading">
        <button type="button" class="lists__toggle" :aria-expanded="moreOpen" @click="moreOpen = !moreOpen">
          {{ t('listsMore') }}
          <svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M3 5.5 8 10.5l5-5" /></svg>
        </button>
      </h3>
      <ul v-if="moreOpen" class="lists__rows">
        <ListRow
          v-for="list in extra"
          :key="list.unique_list_id"
          :list="list"
          action="subscribe"
          :busy="saving === list.unique_list_id"
          :disabled="Boolean(saving)"
          @act="change($event, 'added')"
        />
      </ul>
    </section>
  </div>
</template>

<style scoped>
.lists { display: flex; flex-direction: column; gap: var(--s-6); }
.lists__title { font-size: var(--t-lg); }

.lists__msg { min-height: 1.6em; color: var(--c-ink); font-weight: var(--w-semi); }
/* Empty, it stays in the page so screen readers hear what fills it, but takes
 * no room: out of flow, it adds no gap either. */
.lists__msg:empty { position: absolute; min-height: 0; }
.lists__msg--bad { color: var(--c-red); }

.lists__section { display: flex; flex-direction: column; gap: var(--s-3); }
.lists__heading { font-size: var(--t-lead); }
.lists__toggle { display: inline-flex; align-items: center; gap: var(--s-2); min-height: 2.75rem; padding: 0; font: inherit; color: inherit; background: none; border: 0; cursor: pointer; }
.lists__toggle svg { width: 1rem; height: 1rem; fill: none; stroke: var(--c-red); stroke-width: 2.2; transition: transform 150ms; }
.lists__toggle[aria-expanded='true'] svg { transform: rotate(180deg); }
@media (prefers-reduced-motion: reduce) { .lists__toggle svg { transition: none; } }
.lists__rows { display: flex; flex-direction: column; gap: var(--s-2); margin: 0; padding: 0; list-style: none; }
.lists__empty { color: var(--c-body); }
</style>

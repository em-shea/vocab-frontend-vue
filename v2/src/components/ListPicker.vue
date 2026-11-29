<script setup>
import { useI18n } from 'vue-i18n'

// The drop-down at the top of each practice page (lib/activeList.js). Only
// shown when there is a choice: with one subscribed list it renders nothing.

defineProps({
  lists: { type: Array, required: true }, // [{ list_id, name }]
  modelValue: { type: String, default: null }
})
const emit = defineEmits(['update:modelValue'])
const { t } = useI18n()
</script>

<template>
  <div v-if="lists.length > 1" class="picker">
    <label class="label" for="practice-list">{{ t('practiceList') }}</label>
    <select
      id="practice-list"
      class="picker__select"
      :value="modelValue"
      @change="emit('update:modelValue', $event.target.value)"
    >
      <option v-for="list in lists" :key="list.list_id" :value="list.list_id">{{ list.name }}</option>
    </select>
  </div>
</template>

<style scoped>
.picker { display: flex; flex-direction: column; gap: var(--s-2); max-width: 20rem; }
.picker__select {
  padding: var(--s-3);
  font-family: var(--f-ui);
  font-size: var(--t-body);
  color: var(--c-ink);
  background-color: var(--c-raised);
  border: var(--bw-rule) solid var(--c-ink);
  border-radius: var(--r-sm);
}
</style>

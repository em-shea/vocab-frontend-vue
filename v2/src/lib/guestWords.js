import { ref, watch } from 'vue'
import { api } from '../api/client'
import { useVocabListsStore } from '../stores/vocabLists'

// For signed-out visitors: the latest words one list sent, from the public
// /review endpoint, shaped like user_activity entries so the signed-in
// components can show them unchanged.

const HSK1 = '1ebcad3f-5dfd-6bfe-bda4-acde48001122'
const LATEST = 5

export function useGuestWords () {
  const lists = useVocabListsStore()
  const listId = ref(HSK1)
  const words = ref([])
  const status = ref('loading') // loading | ready | error
  let latest = 0

  async function load () {
    const mine = ++latest
    status.value = 'loading'
    try {
      const { data } = await api.reviewWords({ listId: listId.value, dateRange: 30 })
      if (mine !== latest) return
      // Oldest first from the API.
      words.value = (data?.[listId.value] ?? []).slice(-LATEST).reverse()
        .map((entry) => ({ ...entry, list_id: listId.value }))
      status.value = 'ready'
    } catch {
      if (mine !== latest) return
      words.value = []
      status.value = 'error'
    }
  }

  async function start () {
    await lists.load()
    if (!lists.byId(listId.value) && lists.all.length) listId.value = lists.all[0].list_id
    await load()
    watch(listId, load)
  }

  return { lists, listId, words, status, start, load }
}

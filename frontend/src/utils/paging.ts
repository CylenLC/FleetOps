import { computed, ref } from 'vue'
import { api } from '../api/http'
import { errorMessage, type PageData, type RecordData } from './domain'

export function usePaged(path: () => string, filters: () => RecordData) {
  const items = ref<RecordData[]>([])
  const count = ref(0)
  const current = ref(0)
  const loading = ref(false)
  const error = ref('')
  let request = 0
  const more = computed(() => items.value.length < count.value)
  async function load(reset = true) {
    if (!reset && (loading.value || !more.value)) return
    const ticket = ++request
    if (reset) {
      current.value = 0
      count.value = 0
      items.value = []
    }
    const page = current.value + 1
    loading.value = true
    error.value = ''
    try {
      const query = Object.fromEntries(Object.entries(filters()).filter(([, v]) => v !== '' && v != null))
      const result = await api<PageData>(path(), 'GET', { ...query, page_number: page, limit: 20 })
      if (ticket === request) {
        items.value = [...items.value, ...result.items]
        current.value = page
        count.value = result.total
      }
    } catch (e) {
      if (ticket === request) error.value = errorMessage(e)
    } finally {
      if (ticket === request) loading.value = false
    }
  }
  return { items, count, loading, error, more, load }
}

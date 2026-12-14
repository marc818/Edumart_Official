
import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { useAuthStore } from './auth'
import {
  fetchAdminLockers,
  fetchStudentLockers,
} from '@/services/lockerService'

const POLL_MS = 10000

export const useLockerStore = defineStore('lockers', () => {
  const auth = useAuthStore()

  const data = ref(null)
  const error = ref('')
  const loading = ref(false)

  let timer = null

  const lockers = computed(() => data.value?.lockers ?? [])
  const summary = computed(() => data.value?.summary ?? null)
  const mine = computed(() => data.value?.mine ?? [])

  async function load() {
    if (!auth.isLoggedIn) {
      data.value = null
      error.value = 'Please log in to view locker availability.'
      return
    }

    loading.value = true

    try {
      if (auth.isAdmin) {
        data.value = await fetchAdminLockers()
      } else if (auth.isStudent) {
        data.value = await fetchStudentLockers()
      } else {
        data.value = null
      }

      error.value = ''
    } catch (caught) {
      error.value =
        caught.message || 'Unable to load locker availability.'
    } finally {
      loading.value = false
    }
  }

  function startPolling() {
    stopPolling()

    load()

    timer = window.setInterval(() => {
      load()
    }, POLL_MS)
  }

  function stopPolling() {
    if (timer !== null) {
      window.clearInterval(timer)
      timer = null
    }
  }

  function reset() {
    stopPolling()

    data.value = null
    error.value = ''
    loading.value = false
  }

  return {
    data,
    error,
    loading,
    lockers,
    summary,
    mine,
    load,
    startPolling,
    stopPolling,
    reset,
  }
})


import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import * as adminService from '@/services/adminService'

const POLL_MS = 10000

const DECISION_REASONS = {
  VERIFIED: 'Student information verified.',
  REJECTED: 'Registration rejected by administrator.',
  SUSPENDED: 'Account suspended by administrator.',
}

export const useAdminStore = defineStore('admin', () => {
  const students = ref([])
  const stats = ref(null)
  const message = ref('')
  const loading = ref(false)
  const busyId = ref(null)

  let hasLoaded = false
  let timer = null

  const pendingStudents = computed(() =>
    students.value.filter(
      (student) => student.verification_status === 'PENDING'
    )
  )

  async function loadStudents() {
    // Show loading only during the initial request.
    if (!hasLoaded) {
      loading.value = true
    }

    try {
      students.value = await adminService.fetchStudents()
      hasLoaded = true
    } catch (error) {
      message.value = error.message
    } finally {
      loading.value = false
    }
  }

  async function loadStats() {
    try {
      stats.value = await adminService.fetchStats()
    } catch (error) {
      message.value = error.message
      stats.value = null
    }
  }

  function refresh() {
    return Promise.all([
      loadStudents(),
      loadStats(),
    ])
  }

  // status: VERIFIED | REJECTED | SUSPENDED
  async function decide(student, status) {
    if (busyId.value !== null) return

    busyId.value = student.student_id

    try {
      await adminService.decideStudent(
        student.student_id,
        status,
        DECISION_REASONS[status],
      )

      message.value = `${student.full_name} is now ${status}.`
    } catch (error) {
      message.value = error.message
    } finally {
      busyId.value = null

      // Refresh student records and dashboard statistics.
      await refresh()
    }
  }

  function startPolling() {
    stopPolling()

    refresh()

    timer = window.setInterval(() => {
      refresh()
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

    students.value = []
    stats.value = null
    message.value = ''
    loading.value = false
    busyId.value = null
    hasLoaded = false
  }

  return {
    students,
    stats,
    message,
    loading,
    busyId,
    pendingStudents,
    loadStudents,
    loadStats,
    decide,
    refresh,
    startPolling,
    stopPolling,
    reset,
  }
})

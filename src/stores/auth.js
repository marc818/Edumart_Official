
import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { request } from '@/services/api'

const STORAGE_KEY = 'edumart-account'

function readSavedAccount() {
  try {
    const saved = sessionStorage.getItem(STORAGE_KEY)
    return saved ? JSON.parse(saved) : null
  } catch {
    return null
  }
}

export const useAuthStore = defineStore('auth', () => {
  const account = ref(readSavedAccount())
  const checkingSession = ref(false)
  const sessionChecked = ref(false)

  const isLoggedIn = computed(() => !!account.value)
  const role = computed(() => account.value?.accountType ?? null)
  const isAdmin = computed(() => role.value === 'admin')
  const isStudent = computed(() => role.value === 'student')
  const studentId = computed(() => account.value?.studentId ?? null)
  const adminId = computed(() => account.value?.adminId ?? null)
  const email = computed(() => account.value?.email ?? '')

  const homePath = computed(() =>
    isAdmin.value ? '/admin/dashboard' : '/student/dashboard'
  )

  function setAccount(value) {
    account.value = value

    if (value) {
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify(value))
    } else {
      sessionStorage.removeItem(STORAGE_KEY)
    }
  }

  function setVerificationStatus(status) {
    if (account.value) {
      setAccount({
        ...account.value,
        verificationStatus: status,
      })
    }
  }

  async function checkSession() {
    if (checkingSession.value) return isLoggedIn.value

    checkingSession.value = true

    try {
      const data = await request('/api/auth/me/')

      if (data.authenticated && data.account) {
        setAccount(data.account)
        return true
      }

      setAccount(null)
      return false
    } catch {
      setAccount(null)
      return false
    } finally {
      checkingSession.value = false
      sessionChecked.value = true
    }
  }

  async function logout() {
    try {
      await request('/api/auth/logout/', {
        method: 'POST',
      })
    } finally {
      setAccount(null)
      sessionChecked.value = true
    }
  }

  return {
    account,
    checkingSession,
    sessionChecked,
    isLoggedIn,
    role,
    isAdmin,
    isStudent,
    studentId,
    adminId,
    email,
    homePath,
    setAccount,
    setVerificationStatus,
    checkSession,
    logout,
  }
})

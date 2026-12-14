
<script setup>
import { computed, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { resetPassword } from '@/services/authService'

const route = useRoute()
const router = useRouter()

const token = computed(() => String(route.query.token || ''))

const newPassword = ref('')
const confirmPassword = ref('')

const loading = ref(false)
const success = ref(false)
const errorMessage = ref('')
const showPassword = ref(false)

async function handleSubmit() {
  errorMessage.value = ''

  if (!token.value) {
    errorMessage.value = 'Invalid or missing reset link. Request a new one.'
    return
  }

  if (newPassword.value.length < 8) {
    errorMessage.value = 'Your password must have at least 8 characters.'
    return
  }

  if (newPassword.value !== confirmPassword.value) {
    errorMessage.value = 'Passwords do not match.'
    return
  }

  loading.value = true

  try {
    await resetPassword(token.value, newPassword.value)

    success.value = true

  } catch (error) {
    errorMessage.value =
      error?.message || 'Unable to reset your password. Please try again.'
  } finally {
    loading.value = false
  }
}

function goToLogin() {
  router.push('/login')
}
</script>

<template>
  <main class="reset-page">
    <section class="reset-card">

      <RouterLink to="/" class="reset-brand">
        <span>E</span>EduMart
      </RouterLink>

      <template v-if="success">
        <div class="reset-icon success-icon">✓</div>

        <h1>Password changed!</h1>

        <p class="reset-description">
          Your EduMart password has been successfully updated.
          You can now log in using your new password.
        </p>

        <button class="reset-button" @click="goToLogin">
          Go to login
        </button>
      </template>

      <template v-else>
        <h1>Reset your password</h1>

        <p class="reset-description">
          Create a new password for your EduMart account.
          Your reset link is valid for 15 minutes.
        </p>

        <form @submit.prevent="handleSubmit">

          <label for="newPassword">New password</label>

          <div class="password-input">
            <input
              id="newPassword"
              v-model="newPassword"
              :type="showPassword ? 'text' : 'password'"
              placeholder="Enter new password"
              minlength="8"
              maxlength="128"
              autocomplete="new-password"
              required
            />

            <button
              type="button"
              class="password-toggle"
              @click="showPassword = !showPassword"
            >
              {{ showPassword ? 'Hide' : 'Show' }}
            </button>
          </div>

          <label for="confirmPassword">Confirm new password</label>

          <input
            id="confirmPassword"
            v-model="confirmPassword"
            :type="showPassword ? 'text' : 'password'"
            placeholder="Confirm new password"
            minlength="8"
            maxlength="128"
            autocomplete="new-password"
            required
          />

          <p v-if="errorMessage" class="reset-error" role="alert">
            {{ errorMessage }}
          </p>

          <button
            type="submit"
            class="reset-button"
            :disabled="loading"
          >
            {{ loading ? 'Updating password...' : 'Reset password' }}
          </button>

        </form>
      </template>

      <RouterLink
        v-if="!success"
        to="/login"
        class="back-login"
      >
        ← Back to login
      </RouterLink>

    </section>
  </main>
</template>

<style scoped>
.reset-page {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 24px;
  background: #f7f5f1;
}

.reset-card {
  width: 100%;
  max-width: 440px;
  padding: 40px;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.07);
}

.reset-brand {
  display: inline-block;
  margin-bottom: 32px;
  color: #29251f;
  font-size: 22px;
  font-weight: 700;
  text-decoration: none;
}

.reset-brand span {
  color: #a17b4b;
}

h1 {
  margin-bottom: 12px;
  color: #29251f;
  font-size: 28px;
}

.reset-description {
  margin-bottom: 24px;
  color: #77716a;
  line-height: 1.6;
}

form label {
  display: block;
  margin: 18px 0 8px;
  font-weight: 600;
  font-size: 14px;
}

form input {
  width: 100%;
  padding: 13px;
  border: 1px solid #ddd7ce;
  border-radius: 8px;
  font-size: 14px;
  box-sizing: border-box;
}

.password-input {
  position: relative;
}

.password-input input {
  padding-right: 65px;
}

.password-toggle {
  position: absolute;
  top: 50%;
  right: 12px;
  transform: translateY(-50%);
  border: none;
  background: transparent;
  color: #8b6b45;
  cursor: pointer;
  font-size: 12px;
}

.reset-button {
  width: 100%;
  margin-top: 24px;
  padding: 14px;
  border: none;
  border-radius: 8px;
  background: #701820;
  color: white;
  font-weight: 600;
  cursor: pointer;
}

.reset-button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.reset-error {
  margin-top: 14px;
  color: #c0392b;
  font-size: 13px;
}

.reset-icon {
  width: 48px;
  height: 48px;
  display: grid;
  place-items: center;
  margin-bottom: 20px;
  border-radius: 50%;
  font-size: 24px;
}

.success-icon {
  background: #e7f4e9;
  color: #27833c;
}

.back-login {
  display: block;
  margin-top: 24px;
  color: #8b6b45;
  text-align: center;
  text-decoration: none;
  font-size: 14px;
}
</style>

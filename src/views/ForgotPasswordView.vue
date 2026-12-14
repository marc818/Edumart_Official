
<script setup>
import { ref } from 'vue'
import { RouterLink } from 'vue-router'
import { requestPasswordReset } from '@/services/authService'

const email = ref('')
const loading = ref(false)
const submitted = ref(false)
const errorMessage = ref('')

async function handleSubmit() {
  errorMessage.value = ''
  loading.value = true

  try {
    await requestPasswordReset(email.value)
    submitted.value = true
  } catch (error) {
    errorMessage.value =
      error?.message || 'Unable to process your request. Please try again.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="forgot-page">
    <section class="forgot-card">

      <RouterLink to="/" class="forgot-brand">
        <span>E</span>EduMart
      </RouterLink>

      <template v-if="!submitted">
        <h1>Forgot your password?</h1>

        <p class="forgot-description">
          Enter the email address associated with your EduMart account.
          We will send you a password-reset link if an account exists.
        </p>

        <form @submit.prevent="handleSubmit">
          <label for="email">Email address</label>

          <input
            id="email"
            v-model="email"
            type="email"
            placeholder="you@example.com"
            required
            autocomplete="email"
          />

          <p v-if="errorMessage" class="forgot-error" role="alert">
            {{ errorMessage }}
          </p>

          <button type="submit" :disabled="loading">
            {{ loading ? 'Sending...' : 'Send reset link' }}
          </button>
        </form>
      </template>

      <template v-else>
        <h1>Check your email</h1>

        <p class="forgot-description">
          If an account exists for that email, a password-reset link
          will be sent shortly. Check your inbox and spam folder.
        </p>
      </template>

      <RouterLink to="/login" class="back-login">
        ← Back to login
      </RouterLink>

    </section>
  </main>
</template>

<style scoped>
.forgot-page {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 24px;
  background: #f7f5f1;
}

.forgot-card {
  width: 100%;
  max-width: 440px;
  padding: 40px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.07);
}

.forgot-brand {
  display: inline-block;
  margin-bottom: 32px;
  color: #29251f;
  font-size: 22px;
  font-weight: 700;
  text-decoration: none;
}

.forgot-brand span {
  color: #a17b4b;
}

h1 {
  margin-bottom: 12px;
  color: #29251f;
  font-size: 28px;
}

.forgot-description {
  margin-bottom: 24px;
  color: #77716a;
  line-height: 1.6;
}

form label {
  display: block;
  margin-bottom: 8px;
  font-weight: 600;
}

form input {
  width: 100%;
  padding: 13px;
  margin-bottom: 18px;
  border: 1px solid #ddd7ce;
  border-radius: 8px;
  font-size: 14px;
  box-sizing: border-box;
}

form button {
  width: 100%;
  padding: 14px;
  border: none;
  border-radius: 8px;
  background: #701820;
  color: white;
  font-weight: 600;
  cursor: pointer;
}

form button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.forgot-error {
  margin-bottom: 14px;
  color: #c0392b;
  font-size: 13px;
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

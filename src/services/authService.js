
import { request } from './api'

export async function login(email, password) {
  const data = await request('/api/auth/login/', {
    method: 'POST',
    json: {
      email: email.trim(),
      password,
    },
    fallback: 'Unable to log in.',
  })

  return data.account
}

/**
 * Student registration.
 * formData must contain student details and the Student ID photo.
 */
export async function registerStudent(formData) {
  const data = await request('/api/students/register/', {
    method: 'POST',
    formData,
    fallback: 'Unable to submit verification.',
  })

  return data.student
}

/**
 * Request a password-reset email.
 */
export async function requestPasswordReset(email) {
  return await request('/api/auth/forgot-password/', {
    method: 'POST',
    json: {
      email: email.trim(),
    },
    fallback: 'Unable to request password reset.',
  })
}

/**
 * Submit a new password using the reset token from Gmail.
 */
export async function resetPassword(token, newPassword) {
  return await request('/api/auth/reset-password/', {
    method: 'POST',
    json: {
      token,
      new_password: newPassword,
    },
    fallback: 'Unable to reset password.',
  })
}

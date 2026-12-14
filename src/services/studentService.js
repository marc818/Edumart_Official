
import { request } from './api'

// Fetch the profile of the currently authenticated student.
export async function fetchProfile() {
  const data = await request('/api/students/me/profile/', {
    fallback: 'Unable to load student profile.',
  })

  return data.student
}

// Fetch the verification status of the logged-in student.
export async function fetchVerificationStatus() {
  const data = await request('/api/students/me/verification-status/', {
    fallback: 'Unable to load verification status.',
  })

  return data.student?.verification_status
}

// Update the display name of the logged-in student.
export async function updateDisplayName(displayName) {
  const data = await request('/api/students/me/display-name/', {
    method: 'PATCH',
    json: { displayName },
    fallback: 'Unable to save display name.',
  })

  return data.displayName
}

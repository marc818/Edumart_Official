
import { request } from './api'

// Fetch locker availability for the currently logged-in student.
export async function fetchStudentLockers() {
  return request('/api/students/me/lockers/', {
    fallback: 'Unable to load locker availability.',
  })
}

// Fetch all locker information for the currently logged-in administrator.
export async function fetchAdminLockers() {
  return request('/api/admin/lockers/', {
    fallback: 'Unable to load locker availability.',
  })
}

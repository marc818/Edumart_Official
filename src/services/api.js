export const studentHeaders = () => ({})
export const adminHeaders = () => ({})

export const API_URL =
  import.meta.env.VITE_API_URL || 'http://localhost:8000'



export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

// Get a CSRF token from Django.
export async function getCsrfToken() {
  let response

  try {
    response = await fetch(`${API_URL}/api/auth/csrf/`, {
      method: 'GET',
      credentials: 'include',
    })
  } catch {
    throw new ApiError(
      `Cannot reach the EduMart Django server (${API_URL}).`,
    )
  }

  if (!response.ok) {
    throw new ApiError('Unable to obtain CSRF token.', response.status)
  }

  const data = await response.json()
  return data.csrfToken
}

export async function request(
  path,
  {
    method = 'GET',
    headers = {},
    json,
    formData,
    fallback = 'Request failed.',
  } = {},
) {
  const options = {
    method,
    credentials: 'include',
    headers: { ...headers },
  }

  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method.toUpperCase())) {
    const csrfToken = await getCsrfToken()

    options.headers['X-CSRFToken'] = csrfToken
  }

  if (formData) {
    options.body = formData
  } else if (json !== undefined) {
    options.headers['Content-Type'] = 'application/json'
    options.body = JSON.stringify(json)
  }

  let response

  try {
    response = await fetch(`${API_URL}${path}`, options)
  } catch {
    throw new ApiError(
      `Cannot reach the EduMart Django server (${API_URL}).`,
    )
  }

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    throw new ApiError(
      data?.message || fallback,
      response.status,
    )
  }

  return data
}

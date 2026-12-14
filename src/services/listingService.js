
import { request } from './api'

export async function submitListing(formData) {
  return request('/api/students/me/listings/', {
    method: 'POST',
    formData,
    fallback: 'Unable to submit your item.',
  })
}

export async function fetchMyListings() {
  const data = await request('/api/students/me/listings/', {
    fallback: 'Unable to load your listings.',
  })
  return data.listings || []
}

export async function fetchAdminListings(status = 'PENDING_REVIEW') {
  const data = await request(
    `/api/admin/listings/?status=${encodeURIComponent(status)}`,
    { fallback: 'Unable to load seller listings.' }
  )
  return data.listings || []
}

export async function decideListing(listingId, status, reason = '') {
  return request(`/api/admin/listings/${listingId}/decision/`, {
    method: 'POST',
    json: { status, reason },
    fallback: 'Unable to update listing status.',
  })
}


export async function fetchApprovedListings() {
  const data = await request(
    '/api/listings/approved/',
    {
      fallback: 'Unable to load approved seller listings.'
    }
  )

  return data.listings || []
}
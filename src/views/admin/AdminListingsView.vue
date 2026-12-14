
<script setup>
import { onMounted, ref } from 'vue'

import PanelSection from '@/components/common/PanelSection.vue'
import StatusBadge from '@/components/common/StatusBadge.vue'

import { useToast } from '@/composables/useToast'

import {
  decideListing,
  fetchAdminListings
} from '@/services/listingService'

import { peso } from '@/utils/format'

const { notify } = useToast()

const status = ref('PENDING_REVIEW')
const listings = ref([])
const loading = ref(false)
const busyId = ref(null)
const rejectionReasons = ref({})
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''

  try {
    listings.value = await fetchAdminListings(status.value)
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function decide(listing, decision) {
  const reason = (
    rejectionReasons.value[listing.listing_id] || ''
  ).trim()

  if (decision === 'REJECTED' && !reason) {
    return notify(
      'Enter a reason before rejecting this listing.'
    )
  }

  busyId.value = listing.listing_id

  try {
    const result = await decideListing(
      listing.listing_id,
      decision,
      reason
    )

    notify(result.message || 'Listing review saved.')

    await load()

  } catch (err) {
    notify(err.message)

  } finally {
    busyId.value = null
  }
}

onMounted(load)
</script>

<template>
  <PanelSection title="Seller Listing Review">

    <p class="admin-muted">
      Review product photos and seller information
      before a listing becomes visible in the
      student marketplace.
    </p>

    <div class="listing-review-toolbar">

      <label>
        Filter listings

        <select
          v-model="status"
          @change="load"
        >
          <option value="PENDING_REVIEW">
            Pending review
          </option>

          <option value="APPROVED">
            Approved
          </option>

          <option value="REJECTED">
            Rejected
          </option>

          <option value="ALL">
            All listings
          </option>
        </select>
      </label>

      <button
        class="admin-action"
        type="button"
        @click="load"
      >
        REFRESH
      </button>

    </div>

    <p v-if="loading" class="admin-muted">
      Loading listings…
    </p>

    <p
      v-else-if="error"
      class="listing-error"
      role="alert"
    >
      {{ error }}
    </p>

    <p
      v-else-if="!listings.length"
      class="admin-muted"
    >
      No listings in this category.
    </p>

    <div v-else class="admin-listing-grid">

      <article
        v-for="listing in listings"
        :key="listing.listing_id"
        class="admin-listing-card"
      >

        <div class="admin-listing-photos">

          <img
            v-for="(photo, index) in listing.photos"
            :key="photo"
            :src="photo"
            :alt="`${listing.item_name} photo ${index + 1}`"
          />

        </div>

        <div class="admin-listing-body">

          <div class="admin-listing-title">

            <div>
              <h3>{{ listing.item_name }}</h3>

              <small>
                Seller: {{ listing.seller_name }}
                · ID {{ listing.seller_id }}
              </small>
            </div>

            <StatusBadge
              :status="listing.listing_status"
            />

          </div>

          <p>
            <b>{{ peso(listing.price_centavos / 100) }}</b>
            · {{ listing.category }}
            · {{ listing.condition_label }}
          </p>

          <p class="admin-listing-description">
            {{ listing.description || 'No description provided.' }}
          </p>

          <div
            v-if="
              listing.listing_status === 'PENDING_REVIEW'
              || listing.listing_status === 'PENDING'
            "
            class="admin-listing-actions"
          >

            <label>
              Rejection reason
              (required when rejecting)

              <textarea
                v-model="rejectionReasons[listing.listing_id]"
                rows="2"
                maxlength="2000"
                placeholder="Explain what needs to be corrected."
              ></textarea>
            </label>

            <div class="admin-actions-row">

              <button
                class="admin-action primary"
                :disabled="busyId === listing.listing_id"
                @click="decide(listing, 'APPROVED')"
              >
                APPROVE
              </button>

              <button
                class="admin-action"
                :disabled="busyId === listing.listing_id"
                @click="decide(listing, 'REJECTED')"
              >
                REJECT
              </button>

            </div>

          </div>

        </div>

      </article>

    </div>

  </PanelSection>
</template>


<script setup>
import {
  computed,
  onMounted,
  onBeforeUnmount,
  ref
} from 'vue'

import PanelSection from '@/components/common/PanelSection.vue'
import StatusBadge from '@/components/common/StatusBadge.vue'

import { useStudentStore } from '@/stores/student'
import { useToast } from '@/composables/useToast'

import {
  fetchMyListings,
  submitListing
} from '@/services/listingService'

import { peso } from '@/utils/format'

const student = useStudentStore()
const { notify } = useToast()

const name = ref('')
const category = ref('')
const description = ref('')
const condition = ref('Pre-loved')
const price = ref('')

const files = ref([])
const previews = ref([])
const coverIndex = ref(0)

const listings = ref([])
const loading = ref(false)
const submitting = ref(false)
const error = ref('')

const verified = computed(
  () =>
    String(student.verificationStatus || '').toUpperCase()
    === 'VERIFIED'
)

const categories = [
  'Books & Reviewers',
  'Calculators',
  'Electronics',
  'School Supplies',
  'Engineering Tools',
  'Other'
]

function clearPreviews() {
  previews.value.forEach(url => URL.revokeObjectURL(url))
  previews.value = []
}

function addFiles(event) {
  const incoming = Array.from(event.target.files || [])
  event.target.value = ''

  const combined = [...files.value, ...incoming]

  if (combined.length > 5) {
    notify('You can upload a maximum of five photos.')
    return
  }

  for (const file of incoming) {
    if (![
      'image/jpeg',
      'image/png',
      'image/webp'
    ].includes(file.type)) {
      notify('Use JPG, PNG, or WEBP images only.')
      return
    }

    if (file.size > 5 * 1024 * 1024) {
      notify('Each photo must be 5 MB or smaller.')
      return
    }
  }

  files.value = combined

  clearPreviews()

  previews.value = files.value.map(
    file => URL.createObjectURL(file)
  )

  if (coverIndex.value >= files.value.length) {
    coverIndex.value = 0
  }
}

function removePhoto(index) {
  files.value.splice(index, 1)

  clearPreviews()

  previews.value = files.value.map(
    file => URL.createObjectURL(file)
  )

  if (coverIndex.value >= files.value.length) {
    coverIndex.value = 0
  }
}

function setCover(index) {
  coverIndex.value = index
}

async function loadListings() {
  loading.value = true

  try {
    listings.value = await fetchMyListings()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function submit() {
  if (!verified.value) {
    return notify(
      'Your student account must be verified before selling.'
    )
  }

  if (!files.value.length) {
    return notify('Add at least one product photo.')
  }

  if (
    !name.value.trim() ||
    !category.value ||
    !price.value ||
    Number(price.value) <= 0
  ) {
    return notify(
      'Complete the required product information.'
    )
  }

  submitting.value = true
  error.value = ''

  try {
    const form = new FormData()

    form.append('item_name', name.value.trim())
    form.append('category', category.value)
    form.append('description', description.value.trim())
    form.append('condition_label', condition.value)
    form.append('price', price.value)

    const orderedFiles = [...files.value]

    const [cover] = orderedFiles.splice(
      coverIndex.value,
      1
    )

    orderedFiles.unshift(cover)

    orderedFiles.forEach(file => {
      form.append('photos', file)
    })

    const result = await submitListing(form)

    notify(
      result.message || 'Listing submitted for review.'
    )

    name.value = ''
    category.value = ''
    description.value = ''
    condition.value = 'Pre-loved'
    price.value = ''

    files.value = []
    clearPreviews()
    coverIndex.value = 0

    await loadListings()

  } catch (err) {
    error.value = err.message
    notify(err.message)

  } finally {
    submitting.value = false
  }
}

onMounted(loadListings)
onBeforeUnmount(clearPreviews)
</script>

<template>
  <PanelSection title="Sell an Item">

    <p class="admin-muted">
      List an item you no longer need.
      Upload up to five clear photos.
      The first photo will be used as the cover image.
      Listings appear in the marketplace only after
      administrator approval.
    </p>

    <div v-if="!verified" class="admin-notice">
      Your student account must be verified before
      you can submit a product listing.
    </div>

    <form class="listing-form" @submit.prevent="submit">

      <div class="listing-upload-area">

        <div class="listing-upload-heading">
          <b>Product photos</b>
          <span>{{ files.length }}/5 photos</span>
        </div>

        <div class="listing-photo-grid">

          <div
            v-for="(preview, index) in previews"
            :key="preview"
            class="listing-photo-tile"
            :class="{ 'is-cover': coverIndex === index }"
          >
            <img
              :src="preview"
              :alt="`Product photo ${index + 1}`"
            />

            <span
              v-if="coverIndex === index"
              class="listing-cover-tag"
            >
              COVER
            </span>

            <div class="listing-photo-actions">

              <button
                type="button"
                @click="setCover(index)"
                :disabled="coverIndex === index"
              >
                Set cover
              </button>

              <button
                type="button"
                aria-label="Remove photo"
                @click="removePhoto(index)"
              >
                ×
              </button>

            </div>
          </div>

          <label
            v-if="files.length < 5"
            class="listing-photo-add"
          >
            <span>▧</span>
            <b>Choose photos</b>
            <small>From gallery</small>

            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              multiple
              @change="addFiles"
            />
          </label>

          <label
            v-if="files.length < 5"
            class="listing-photo-add listing-camera-add"
          >
            <span>📷</span>
            <b>Take photo</b>
            <small>Use camera</small>

            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              capture="environment"
              @change="addFiles"
            />
          </label>

        </div>

        <small class="admin-muted">
          JPG, PNG or WEBP · up to 5 MB per photo ·
          maximum 5 photos
        </small>

      </div>

      <div class="listing-form-grid">

        <label>
          Product name
          <input
            v-model="name"
            maxlength="180"
            placeholder="e.g. Scientific calculator"
            required
          />
        </label>

        <label>
          Category
          <select v-model="category" required>
            <option value="" disabled>
              Select a category
            </option>

            <option
              v-for="item in categories"
              :key="item"
              :value="item"
            >
              {{ item }}
            </option>
          </select>
        </label>

        <label>
          Condition
          <select v-model="condition" required>
            <option>Brand New</option>
            <option>Like New</option>
            <option>Pre-loved</option>
            <option>Used - Good</option>
            <option>Used - Fair</option>
          </select>
        </label>

        <label>
          Price (₱)
          <input
            v-model="price"
            type="number"
            min="0.01"
            step="0.01"
            placeholder="0.00"
            required
          />
        </label>

        <label class="listing-full">
          Description
          <textarea
            v-model="description"
            maxlength="5000"
            rows="4"
            placeholder="Describe the item's condition, specifications, inclusions, or defects."
          ></textarea>
        </label>

      </div>

      <div class="listing-submit-row">

        <span class="admin-muted">
          Your listing will be marked Pending Review.
        </span>

        <button
          class="admin-action primary"
          type="submit"
          :disabled="submitting || !verified"
        >
          {{
            submitting
              ? 'SUBMITTING…'
              : 'SUBMIT FOR APPROVAL'
          }}
        </button>

      </div>

      <p
        v-if="error"
        class="listing-error"
        role="alert"
      >
        {{ error }}
      </p>

    </form>

  </PanelSection>

  <PanelSection title="My Listings">

    <p v-if="loading" class="admin-muted">
      Loading your listings…
    </p>

    <p
      v-else-if="!listings.length"
      class="admin-muted"
    >
      You have not submitted any items yet.
    </p>

    <div v-else class="seller-listing-list">

      <article
        v-for="listing in listings"
        :key="listing.listing_id"
        class="seller-listing-row"
      >

        <img
          v-if="listing.photos?.length"
          :src="listing.photos[0]"
          :alt="listing.item_name"
        />

        <div class="seller-listing-info">

          <b>{{ listing.item_name }}</b>

          <small>
            {{ listing.category }} ·
            {{ peso(listing.price_centavos / 100) }}
          </small>

          <small
            v-if="
              listing.listing_status === 'REJECTED'
              && listing.review_reason
            "
          >
            Reason: {{ listing.review_reason }}
          </small>

        </div>

        <StatusBadge :status="listing.listing_status" />

      </article>

    </div>

  </PanelSection>
</template>

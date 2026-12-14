
<script setup>
import { computed, onMounted, ref } from 'vue'

import PanelSection from '@/components/common/PanelSection.vue'
import ItemCard from '@/components/marketplace/ItemCard.vue'
import MyLockerBanner from '@/components/lockers/MyLockerBanner.vue'

import { useCatalogStore } from '@/stores/catalog'
import { useLockerStore } from '@/stores/lockers'

import { fetchApprovedListings } from '@/services/listingService'
import { peso } from '@/utils/format'

const catalog = useCatalogStore()
const lockers = useLockerStore()

const query = ref('')
const category = ref('All')
const sort = ref('recommended')

const sellerListings = ref([])
const sellerLoading = ref(false)
const sellerError = ref('')

async function loadSellerListings() {
  sellerLoading.value = true
  sellerError.value = ''

  try {
    sellerListings.value = await fetchApprovedListings()
  } catch (err) {
    sellerError.value = err.message || 'Unable to load student listings.'
  } finally {
    sellerLoading.value = false
  }
}

onMounted(() => {
  loadSellerListings()
})

const categories = computed(() => {
  const names = [
    ...catalog.items.map(item => item.category),
    ...sellerListings.value.map(item => item.category)
  ]

  return ['All', ...new Set(names.filter(Boolean))]
})

const visibleItems = computed(() => {
  const search = query.value.toLowerCase()

  const filtered = catalog.items.filter(item =>
    (category.value === 'All' || item.category === category.value) &&
    `${item.name} ${item.category} ${item.seller}`
      .toLowerCase()
      .includes(search)
  )

  return [...filtered].sort((a, b) => {
    if (sort.value === 'low') return a.price - b.price
    if (sort.value === 'high') return b.price - a.price
    if (sort.value === 'name') return a.name.localeCompare(b.name)
    return a.id - b.id
  })
})

const visibleSellerListings = computed(() => {
  const search = query.value.toLowerCase()

  const filtered = sellerListings.value.filter(item =>
    (category.value === 'All' || item.category === category.value) &&
    `${item.item_name} ${item.category} ${item.seller_name || ''}`
      .toLowerCase()
      .includes(search)
  )

  return [...filtered].sort((a, b) => {
    if (sort.value === 'low') {
      return a.price_centavos - b.price_centavos
    }

    if (sort.value === 'high') {
      return b.price_centavos - a.price_centavos
    }

    if (sort.value === 'name') {
      return a.item_name.localeCompare(b.item_name)
    }

    return new Date(b.created_at) - new Date(a.created_at)
  })
})

const totalVisibleItems = computed(() =>
  visibleItems.value.length + visibleSellerListings.value.length
)

const headerNote = computed(() => {
  const summary = lockers.summary
  const lockerText = summary
    ? ` · ${summary.available} of ${summary.total} lockers free`
    : ''

  return `${totalVisibleItems.value} items available${lockerText}`
})
</script>

<template>
  <MyLockerBanner show-view-button />

  <PanelSection title="Marketplace">
    <template #head>
      <span>{{ headerNote }}</span>
    </template>

    <div class="student-toolbar">
      <input
        v-model="query"
        placeholder="Search textbooks, tools, calculators, reviewers..."
        aria-label="Search marketplace"
      />

      <select v-model="sort">
        <option value="recommended">Sort: Recommended</option>
        <option value="low">Price: Low to High</option>
        <option value="high">Price: High to Low</option>
        <option value="name">Name: A-Z</option>
      </select>
    </div>

    <div class="student-chips">
      <button
        v-for="name in categories"
        :key="name"
        :class="{ active: category === name }"
        @click="category = name"
      >
        {{ name }}
      </button>
    </div>

    <PanelSection title="Available Materials">
      <div class="student-grid">
        <ItemCard
          v-for="item in visibleItems"
          :key="item.id"
          :item="item"
          show-condition
        />
      </div>

      <p
        v-if="!visibleItems.length"
        class="admin-muted"
      >
        No catalog materials found.
      </p>
    </PanelSection>

    <PanelSection title="Student Seller Listings">
      <p class="admin-muted">
        Products posted by students and approved by the administrator.
      </p>

      <p
        v-if="sellerLoading"
        class="admin-muted"
      >
        Loading student listings...
      </p>

      <p
        v-else-if="sellerError"
        class="listing-error"
        role="alert"
      >
        {{ sellerError }}
      </p>

      <div
        v-else-if="visibleSellerListings.length"
        class="student-grid"
      >
        <article
          v-for="listing in visibleSellerListings"
          :key="listing.listing_id"
          class="student-item seller-marketplace-card"
        >
          <div class="seller-marketplace-image">
            <img
              v-if="listing.photos?.length"
              :src="listing.photos[0]"
              :alt="listing.item_name"
              loading="lazy"
            />

            <span v-else>No photo available</span>
          </div>

          <small>{{ listing.category }}</small>

          <h3>{{ listing.item_name }}</h3>

          <p>
            Sold by {{ listing.seller_name || 'Student seller' }}
          </p>

          <div class="student-item-bottom">
            <div>
              <strong>
                {{ peso(listing.price_centavos / 100) }}
              </strong>

              <span class="admin-badge pending">
                {{ listing.condition_label }}
              </span>
            </div>

            <span class="seller-approved-label">
              ADMIN APPROVED
            </span>
          </div>
        </article>
      </div>

      <p
        v-else
        class="admin-muted"
      >
        No approved student listings found.
      </p>

      <button
        v-if="sellerError"
        class="admin-action"
        type="button"
        @click="loadSellerListings"
      >
        RETRY
      </button>
    </PanelSection>
  </PanelSection>
</template>

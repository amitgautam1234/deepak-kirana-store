<template>
  <div class="container py-4">
    <div class="row g-4">
      <!-- Category Sidebar -->
      <aside class="col-lg-3">
        <div class="bg-white border rounded-4 p-3 shadow-sm sticky-lg-top" style="top: 86px;">
          <div class="d-flex justify-content-between align-items-center mb-3">
            <h6 class="fw-bold mb-0"><i class="bi bi-funnel text-success me-1"></i>Categories</h6>
            <button
              v-if="selectedCategory || searchQuery || onOffer"
              class="btn btn-link btn-sm text-danger p-0 text-decoration-none"
              @click="clearFilters"
            >
              Reset
            </button>
          </div>
          <div class="list-group list-group-flush small">
            <button
              type="button"
              class="list-group-item list-group-item-action border-0 rounded-3 mb-1"
              :class="{ 'bg-success text-white fw-semibold': !selectedCategory }"
              @click="selectCategory('')"
            >
              All Groceries
            </button>
            <button
              v-for="cat in categories"
              :key="cat.id"
              type="button"
              class="list-group-item list-group-item-action border-0 rounded-3 mb-1 d-flex justify-content-between align-items-center"
              :class="{ 'bg-success text-white fw-semibold': selectedCategory === cat.slug }"
              @click="selectCategory(cat.slug)"
            >
              <span class="text-truncate">{{ cat.name }}</span>
              <span class="badge rounded-pill" :class="selectedCategory === cat.slug ? 'bg-warning text-dark' : 'bg-light text-muted'">
                {{ cat.product_count || 0 }}
              </span>
            </button>
          </div>
        </div>
      </aside>

      <!-- Main Product Grid -->
      <div class="col-lg-9">
        <div class="bg-white border rounded-4 p-3 mb-4 shadow-sm d-flex flex-wrap justify-content-between align-items-center gap-3">
          <div>
            <h1 class="h5 fw-bold mb-0">{{ headingText }}</h1>
            <small class="text-muted">{{ meta.total }} products found</small>
          </div>

          <div class="d-flex flex-wrap align-items-center gap-2">
            <div class="form-check form-switch mb-0 me-2 small">
              <input id="offerSwitch" v-model="onOffer" class="form-check-input" type="checkbox" @change="fetchProducts(1)" />
              <label class="form-check-label" for="offerSwitch">On Offer</label>
            </div>
            <select v-model="sortBy" class="form-select form-select-sm" style="width: auto;" @change="fetchProducts(1)">
              <option value="popular">Sort: Popular</option>
              <option value="price_asc">Price: Low to High</option>
              <option value="price_desc">Price: High to Low</option>
              <option value="discount">Biggest Discount</option>
              <option value="newest">Newest First</option>
            </select>
          </div>
        </div>

        <div v-if="loading" class="text-center py-5">
          <div class="spinner-border text-success" role="status"></div>
          <p class="text-muted small mt-2">Loading fresh groceries...</p>
        </div>

        <div v-else-if="!products.length" class="bg-white border rounded-4 p-5 text-center">
          <i class="bi bi-basket2 display-4 text-muted"></i>
          <h5 class="mt-3 fw-bold">No products matched your search</h5>
          <p class="text-muted small">Try clearing filters or searching for another item like atta, milk, or apples.</p>
          <button class="btn btn-dks-primary btn-sm px-4" @click="clearFilters">Show All Products</button>
        </div>

        <div v-else>
          <div class="row g-3">
            <div class="col-6 col-md-4" v-for="p in products" :key="p.id">
              <ProductCard :product="p" />
            </div>
          </div>

          <!-- Pagination -->
          <nav v-if="meta.pages > 1" class="mt-4 d-flex justify-content-center">
            <ul class="pagination pagination-sm">
              <li class="page-item" :class="{ disabled: !meta.has_prev }">
                <button class="page-link" @click="fetchProducts(meta.page - 1)">Previous</button>
              </li>
              <li
                v-for="n in meta.pages"
                :key="n"
                class="page-item"
                :class="{ active: n === meta.page }"
              >
                <button class="page-link" @click="fetchProducts(n)">{{ n }}</button>
              </li>
              <li class="page-item" :class="{ disabled: !meta.has_next }">
                <button class="page-link" @click="fetchProducts(meta.page + 1)">Next</button>
              </li>
            </ul>
          </nav>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { mapState } from 'vuex'
import api from '@/services/api'
import ProductCard from '@/components/ProductCard.vue'

export default {
  name: 'ProductsView',
  components: { ProductCard },
  data() {
    return {
      loading: true,
      products: [],
      meta: { page: 1, pages: 1, total: 0, has_next: false, has_prev: false },
      selectedCategory: this.$route.query.category || '',
      searchQuery: this.$route.query.q || '',
      sortBy: this.$route.query.sort || 'popular',
      onOffer: this.$route.query.on_offer === '1'
    }
  },
  computed: {
    ...mapState(['categories']),
    headingText() {
      if (this.searchQuery) return `Search results for "${this.searchQuery}"`
      if (this.selectedCategory) {
        const found = this.categories.find((c) => c.slug === this.selectedCategory)
        return found ? found.name : 'Category Products'
      }
      if (this.onOffer) return 'Special Offers & Discounts'
      return 'All Grocery Products'
    }
  },
  watch: {
    '$route.query'(q) {
      this.selectedCategory = q.category || ''
      this.searchQuery = q.q || ''
      this.onOffer = q.on_offer === '1'
      this.fetchProducts(1)
    }
  },
  created() {
    this.fetchProducts(1)
  },
  methods: {
    async fetchProducts(page = 1) {
      this.loading = true
      try {
        const params = {
          page,
          per_page: 12,
          sort: this.sortBy
        }
        if (this.selectedCategory) params.category = this.selectedCategory
        if (this.searchQuery) params.q = this.searchQuery
        if (this.onOffer) params.on_offer = 1
        if (this.$route.query.featured === '1') params.featured = 1
        if (this.$route.query.bestseller === '1') params.bestseller = 1

        const res = await api.get('/products', { params })
        this.products = res.data.data || []
        this.meta = res.data.meta || this.meta
      } finally {
        this.loading = false
      }
    },
    selectCategory(slug) {
      this.selectedCategory = slug
      this.$router.replace({ query: slug ? { category: slug } : {} }).catch(() => {})
      this.fetchProducts(1)
    },
    clearFilters() {
      this.selectedCategory = ''
      this.searchQuery = ''
      this.onOffer = false
      this.sortBy = 'popular'
      this.$router.replace({ query: {} }).catch(() => {})
      this.fetchProducts(1)
    }
  }
}
</script>

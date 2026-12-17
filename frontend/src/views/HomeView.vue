<template>
  <div class="container py-4">
    <!-- Hero Promotional Banner -->
    <section class="dks-hero p-4 p-md-5 mb-5">
      <div class="row align-items-center g-4">
        <div class="col-lg-7">
          <span class="badge bg-warning text-dark fw-bold px-3 py-2 rounded-pill mb-3">
            <i class="bi bi-lightning-charge-fill me-1"></i> Express Local Delivery &bull; Cash on Delivery
          </span>
          <h1 class="display-5 fw-bold mb-3">
            Fresh Groceries from <span class="text-warning">Deepak Kirana Store</span>
          </h1>
          <p class="lead text-white-50 mb-4" style="max-width: 540px;">
            Farm-fresh fruits, daily vegetables, pure dairy, atta, rice, dal, spices &amp; household essentials delivered right to your doorstep.
          </p>
          <div class="d-flex flex-wrap gap-3">
            <router-link to="/products" class="btn btn-dks-yellow btn-lg px-4">
              Shop Groceries <i class="bi bi-arrow-right ms-1"></i>
            </router-link>
            <router-link to="/products?on_offer=1" class="btn btn-outline-light btn-lg px-4 rounded-3">
              View Special Offers
            </router-link>
          </div>
          <div class="mt-4 d-flex flex-wrap gap-4 small text-white-50">
            <span><i class="bi bi-check-circle-fill text-warning me-1"></i> Free delivery over &#8377;499</span>
            <span><i class="bi bi-check-circle-fill text-warning me-1"></i> Use code <strong class="text-white">WELCOME10</strong> for 10% off</span>
          </div>
        </div>
        <div class="col-lg-5 d-none d-lg-block text-end">
          <img
            src="https://images.unsplash.com/photo-1542838132-92c53300491e?auto=format&fit=crop&w=800&q=80"
            alt="Fresh groceries at Deepak Kirana Store"
            class="img-fluid rounded-4 shadow-lg"
            style="max-height: 310px; object-fit: cover; border: 3px solid rgba(250, 204, 21, 0.5);"
          />
        </div>
      </div>
    </section>

    <!-- Delivery & Trust Strip -->
    <section class="row g-3 mb-5">
      <div class="col-6 col-md-3" v-for="item in trustItems" :key="item.title">
        <div class="bg-white border rounded-4 p-3 h-100 d-flex align-items-center gap-3 shadow-sm">
          <div class="rounded-3 bg-success-subtle text-success p-2 fs-4 lh-1">
            <i :class="item.icon"></i>
          </div>
          <div>
            <div class="fw-bold small">{{ item.title }}</div>
            <div class="text-muted" style="font-size: 0.78rem;">{{ item.sub }}</div>
          </div>
        </div>
      </div>
    </section>

    <!-- Shop by Category -->
    <section class="mb-5">
      <div class="d-flex justify-content-between align-items-center mb-3">
        <div>
          <h2 class="h4 fw-bold mb-0">Shop by Category</h2>
          <small class="text-muted">Everything your kitchen needs, organized neatly</small>
        </div>
        <router-link to="/products" class="text-success fw-semibold text-decoration-none small">
          View All <i class="bi bi-chevron-right"></i>
        </router-link>
      </div>

      <div class="row g-3">
        <div class="col-6 col-sm-4 col-md-3 col-lg-2" v-for="cat in categories" :key="cat.id">
          <router-link :to="`/products?category=${cat.slug}`" class="dks-cat-card h-100">
            <img :src="cat.image_url" :alt="cat.name" class="dks-cat-img" loading="lazy" />
            <div class="p-2 text-center">
              <div class="fw-semibold small text-truncate">{{ cat.name }}</div>
            </div>
          </router-link>
        </div>
      </div>
    </section>

    <!-- Best-Selling Products -->
    <section class="mb-5">
      <div class="d-flex justify-content-between align-items-center mb-3">
        <div>
          <h2 class="h4 fw-bold mb-0">Best-Selling Essentials</h2>
          <small class="text-muted">Most ordered items by neighborhood families</small>
        </div>
        <router-link to="/products?bestseller=1" class="text-success fw-semibold text-decoration-none small">
          See All <i class="bi bi-chevron-right"></i>
        </router-link>
      </div>

      <div v-if="loading" class="text-center py-5">
        <div class="spinner-border text-success" role="status"></div>
      </div>
      <div v-else class="row g-3">
        <div class="col-6 col-md-4 col-lg-3" v-for="p in bestsellers" :key="p.id">
          <ProductCard :product="p" />
        </div>
      </div>
    </section>

    <!-- Special Offers & Coupons -->
    <section v-if="coupons.length" class="mb-5">
      <div class="bg-warning-subtle border border-warning rounded-4 p-4">
        <div class="d-flex flex-wrap justify-content-between align-items-center mb-3 gap-2">
          <div>
            <h2 class="h4 fw-bold mb-0 text-dark">
              <i class="bi bi-tags-fill text-success me-2"></i>Special Offers &amp; Discount Coupons
            </h2>
            <small class="text-secondary">Apply these codes in your cart for instant savings</small>
          </div>
          <router-link to="/products?on_offer=1" class="btn btn-sm btn-dks-primary">
            Shop Discounted Items
          </router-link>
        </div>
        <div class="row g-3">
          <div class="col-md-4" v-for="c in coupons" :key="c.id">
            <div class="bg-white rounded-3 p-3 border h-100 d-flex flex-column justify-content-between">
              <div>
                <span class="badge bg-success mb-2">{{ c.code }}</span>
                <p class="small fw-medium mb-1">{{ c.description }}</p>
                <div class="text-muted" style="font-size: 0.75rem;">
                  Min. order &#8377;{{ c.min_order_amount }}
                </div>
              </div>
              <button
                type="button"
                class="btn btn-sm btn-outline-success mt-2 align-self-start"
                @click="copyCode(c.code)"
              >
                <i class="bi bi-clipboard me-1"></i>Copy Code
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Featured Products -->
    <section class="mb-5">
      <div class="d-flex justify-content-between align-items-center mb-3">
        <div>
          <h2 class="h4 fw-bold mb-0">Featured Picks</h2>
          <small class="text-muted">Hand-picked quality staples and fresh produce</small>
        </div>
        <router-link to="/products?featured=1" class="text-success fw-semibold text-decoration-none small">
          Explore More <i class="bi bi-chevron-right"></i>
        </router-link>
      </div>
      <div class="row g-3">
        <div class="col-6 col-md-4 col-lg-3" v-for="p in featured" :key="p.id">
          <ProductCard :product="p" />
        </div>
      </div>
    </section>

    <!-- Meet the Store Owner Section (Supplied Photograph) -->
    <section class="dks-owner-card p-4 p-md-5 mb-4">
      <div class="row align-items-center g-4">
        <div class="col-md-4 text-center">
          <img
            src="/images/owner-deepak.jpg"
            alt="Deepak Kumar — Owner of Deepak Kirana Store"
            class="dks-owner-photo"
          />
          <div class="mt-3">
            <h5 class="fw-bold mb-0 text-success">Deepak Kumar</h5>
            <small class="text-muted fw-medium">Founder &amp; Store Owner</small>
          </div>
        </div>
        <div class="col-md-8">
          <span class="badge bg-success-subtle text-success fw-semibold px-3 py-2 rounded-pill mb-3">
            <i class="bi bi-shop me-1"></i> Your Local Neighborhood Kirana, Now Online
          </span>
          <h2 class="h3 fw-bold mb-3">Personal Care &amp; Freshness You Can Trust</h2>
          <p class="text-secondary mb-3" style="line-height: 1.7;">
            Welcome to <strong>Deepak Kirana Store</strong>! Just like visiting our shop counter in person,
            every order you place online is personally hand-checked for freshness, genuine branded quality,
            and honest neighborhood pricing before it leaves our store.
          </p>
          <p class="text-secondary mb-4" style="line-height: 1.7;">
            Whether it is your morning milk, monthly atta &amp; rice basket, or evening snacks, we deliver
            quickly across our local area with easy Cash on Delivery.
          </p>
          <div class="d-flex flex-wrap gap-3">
            <router-link to="/contact" class="btn btn-dks-primary px-4">
              <i class="bi bi-chat-dots me-1"></i> Contact Deepak
            </router-link>
            <a href="tel:+919876543210" class="btn btn-outline-success px-4 rounded-3">
              <i class="bi bi-telephone me-1"></i> +91 98765 43210
            </a>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script>
import { mapState } from 'vuex'
import api from '@/services/api'
import ProductCard from '@/components/ProductCard.vue'

export default {
  name: 'HomeView',
  components: { ProductCard },
  data() {
    return {
      loading: true,
      bestsellers: [],
      featured: [],
      coupons: [],
      trustItems: [
        { icon: 'bi bi-truck', title: 'Fast Delivery', sub: 'Quick local doorstep drop' },
        { icon: 'bi bi-cash-coin', title: 'Cash on Delivery', sub: 'Pay easily at your door' },
        { icon: 'bi bi-patch-check-fill', title: '100% Genuine', sub: 'Fresh & sealed products' },
        { icon: 'bi bi-gift-fill', title: 'Free Delivery', sub: 'On orders above ₹499' }
      ]
    }
  },
  computed: {
    ...mapState(['categories'])
  },
  async created() {
    try {
      const [bestRes, featRes, coupRes] = await Promise.all([
        api.get('/products', { params: { bestseller: 1, per_page: 8 } }),
        api.get('/products', { params: { featured: 1, per_page: 8 } }),
        api.get('/coupons/active')
      ])
      this.bestsellers = bestRes.data.data || []
      this.featured = featRes.data.data || []
      this.coupons = coupRes.data.data || []
    } finally {
      this.loading = false
    }
  },
  methods: {
    copyCode(code) {
      if (navigator.clipboard) {
        navigator.clipboard.writeText(code)
      }
      this.$store.dispatch('notify', { message: `Coupon code ${code} copied!` })
    }
  }
}
</script>

<template>
  <div class="container py-4">
    <div v-if="loading" class="text-center py-5">
      <div class="spinner-border text-success"></div>
    </div>

    <div v-else-if="!product" class="bg-white rounded-4 border p-5 text-center">
      <h4>Product not found</h4>
      <router-link to="/products" class="btn btn-dks-primary mt-2">Back to Shop</router-link>
    </div>

    <div v-else>
      <nav aria-label="breadcrumb" class="mb-3 small">
        <ol class="breadcrumb mb-0">
          <li class="breadcrumb-item"><router-link to="/">Home</router-link></li>
          <li class="breadcrumb-item">
            <router-link :to="`/products?category=${product.category_slug}`">{{ product.category_name }}</router-link>
          </li>
          <li class="breadcrumb-item active">{{ product.name }}</li>
        </ol>
      </nav>

      <div class="bg-white border rounded-4 p-4 shadow-sm mb-5">
        <div class="row g-4 align-items-center">
          <div class="col-md-5">
            <div class="position-relative rounded-4 overflow-hidden bg-light" style="height: 340px;">
              <img :src="product.image_url" :alt="product.name" class="w-100 h-100" style="object-fit: cover;" />
              <span v-if="product.discount_percentage > 0" class="dks-discount-badge fs-6 px-3 py-1">
                {{ product.discount_percentage }}% OFF
              </span>
            </div>
          </div>

          <div class="col-md-7">
            <span class="badge bg-success-subtle text-success mb-2">{{ product.category_name }}</span>
            <h1 class="h3 fw-bold mb-1">{{ product.name }}</h1>
            <div class="text-muted small mb-3">
              <span v-if="product.brand">Brand: <strong>{{ product.brand }}</strong> &bull; </span>
              Unit: <strong>{{ product.unit }}</strong> &bull; SKU: {{ product.sku }}
            </div>

            <div class="d-flex align-items-baseline gap-3 mb-3">
              <span class="display-6 fw-bold text-success">&#8377;{{ product.selling_price.toFixed(0) }}</span>
              <span v-if="product.original_price > product.selling_price" class="fs-5 text-muted text-decoration-line-through">
                &#8377;{{ product.original_price.toFixed(0) }}
              </span>
              <span v-if="product.discount_percentage > 0" class="badge bg-warning text-dark">
                Save &#8377;{{ (product.original_price - product.selling_price).toFixed(0) }}
              </span>
            </div>

            <p class="text-secondary mb-4">{{ product.description }}</p>

            <div class="mb-4">
              <span v-if="product.in_stock" class="badge bg-success-subtle text-success px-3 py-2">
                <i class="bi bi-check-circle me-1"></i> In Stock ({{ product.stock_quantity }} available)
              </span>
              <span v-else class="badge bg-danger-subtle text-danger px-3 py-2">
                <i class="bi bi-x-circle me-1"></i> Currently Out of Stock
              </span>
            </div>

            <div class="d-flex flex-wrap align-items-center gap-3">
              <div v-if="cartItem" class="dks-qty-pill fs-5">
                <button @click="updateQty(cartItem.quantity - 1)">&minus;</button>
                <span class="px-3">{{ cartItem.quantity }}</span>
                <button :disabled="cartItem.quantity >= product.stock_quantity" @click="updateQty(cartItem.quantity + 1)">+</button>
              </div>
              <button
                v-else
                class="btn btn-dks-primary btn-lg px-5"
                :disabled="!product.in_stock || busy"
                @click="addToCart"
              >
                <i class="bi bi-cart-plus me-2"></i>Add to Cart
              </button>
              <router-link to="/cart" class="btn btn-outline-success btn-lg">Go to Cart</router-link>
            </div>
          </div>
        </div>
      </div>

      <section v-if="product.related_products && product.related_products.length">
        <h3 class="h5 fw-bold mb-3">Similar Products</h3>
        <div class="row g-3">
          <div class="col-6 col-md-3" v-for="rp in product.related_products" :key="rp.id">
            <ProductCard :product="rp" />
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script>
import api from '@/services/api'
import ProductCard from '@/components/ProductCard.vue'

export default {
  name: 'ProductDetailView',
  components: { ProductCard },
  data() {
    return { loading: true, busy: false, product: null }
  },
  computed: {
    cartItem() {
      return this.product ? this.$store.getters.cartItemByProductId(this.product.id) : null
    }
  },
  watch: {
    '$route.params.slug'() {
      this.loadProduct()
    }
  },
  created() {
    this.loadProduct()
  },
  methods: {
    async loadProduct() {
      this.loading = true
      try {
        const res = await api.get(`/products/${this.$route.params.slug}`)
        this.product = res.data.data
      } catch (e) {
        this.product = null
      } finally {
        this.loading = false
      }
    },
    async addToCart() {
      this.busy = true
      try {
        await this.$store.dispatch('addToCart', { productId: this.product.id, quantity: 1 })
      } finally {
        this.busy = false
      }
    },
    async updateQty(qty) {
      this.busy = true
      try {
        await this.$store.dispatch('updateCartItem', { itemId: this.cartItem.id, quantity: qty })
      } finally {
        this.busy = false
      }
    }
  }
}
</script>

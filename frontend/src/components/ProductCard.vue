<template>
  <div class="dks-product-card">
    <router-link :to="`/products/${product.slug}`" class="dks-product-img-wrap text-decoration-none">
      <img
        :src="product.image_url || fallbackImg"
        :alt="product.name"
        class="dks-product-img"
        loading="lazy"
        @error="onImgError"
      />
      <span v-if="product.discount_percentage > 0" class="dks-discount-badge">
        {{ product.discount_percentage }}% OFF
      </span>
      <span v-if="product.is_demo" class="dks-demo-badge" title="Sample demonstration price">
        Sample
      </span>
    </router-link>

    <div class="p-3 d-flex flex-column flex-grow-1">
      <div class="text-muted small mb-1 text-truncate">{{ product.category_name }}</div>
      <router-link
        :to="`/products/${product.slug}`"
        class="fw-semibold text-dark text-decoration-none mb-1"
        style="display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; min-height: 2.6em;"
      >
        {{ product.name }}
      </router-link>
      <div class="small text-secondary mb-3">{{ product.unit }}</div>

      <div class="mt-auto d-flex align-items-center justify-content-between gap-2">
        <div>
          <div class="fw-bold fs-6 text-dark">&#8377;{{ formatPrice(product.selling_price) }}</div>
          <div v-if="product.original_price > product.selling_price" class="text-muted text-decoration-line-through small">
            &#8377;{{ formatPrice(product.original_price) }}
          </div>
        </div>

        <div v-if="!product.in_stock">
          <span class="badge bg-secondary-subtle text-secondary border px-2 py-2">Out of Stock</span>
        </div>

        <div v-else-if="cartItem" class="dks-qty-pill">
          <button type="button" :disabled="busy" @click="changeQty(cartItem.quantity - 1)">&minus;</button>
          <span class="px-2 small">{{ cartItem.quantity }}</span>
          <button
            type="button"
            :disabled="busy || cartItem.quantity >= product.stock_quantity"
            @click="changeQty(cartItem.quantity + 1)"
          >
            +
          </button>
        </div>

        <button
          v-else
          type="button"
          class="btn btn-sm btn-outline-success fw-bold px-3 py-2 rounded-3"
          :disabled="busy"
          @click="addItem"
        >
          <i class="bi bi-plus-lg"></i> ADD
        </button>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ProductCard',
  props: {
    product: { type: Object, required: true }
  },
  data() {
    return {
      busy: false,
      fallbackImg: 'https://images.unsplash.com/photo-1542838132-92c53300491e?auto=format&fit=crop&w=600&q=80'
    }
  },
  computed: {
    cartItem() {
      return this.$store.getters.cartItemByProductId(this.product.id)
    }
  },
  methods: {
    formatPrice(val) {
      return Number(val || 0).toFixed(0)
    },
    onImgError(e) {
      e.target.src = this.fallbackImg
    },
    async addItem() {
      this.busy = true
      try {
        await this.$store.dispatch('addToCart', { productId: this.product.id, quantity: 1 })
      } finally {
        this.busy = false
      }
    },
    async changeQty(qty) {
      if (!this.cartItem) return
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

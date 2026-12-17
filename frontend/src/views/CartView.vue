<template>
  <div class="container py-4">
    <h1 class="h3 fw-bold mb-4"><i class="bi bi-cart3 text-success me-2"></i>Your Shopping Cart</h1>

    <div v-if="!cart.items || !cart.items.length" class="bg-white border rounded-4 p-5 text-center shadow-sm">
      <i class="bi bi-cart-x display-3 text-muted"></i>
      <h4 class="mt-3 fw-bold">Your grocery basket is empty</h4>
      <p class="text-muted">Add fresh fruits, vegetables, staples, or daily essentials to get started.</p>
      <router-link to="/products" class="btn btn-dks-primary btn-lg px-4 mt-2">Browse Products</router-link>
    </div>

    <div v-else class="row g-4">
      <!-- Items List -->
      <div class="col-lg-8">
        <!-- Free Delivery Progress -->
        <div
          v-if="summary.amount_for_free_delivery > 0"
          class="alert alert-warning border-0 rounded-4 d-flex align-items-center gap-2 mb-3 small fw-medium"
        >
          <i class="bi bi-truck fs-5"></i>
          <span>Add items worth <strong>&#8377;{{ summary.amount_for_free_delivery.toFixed(0) }}</strong> more for <strong>FREE Delivery</strong>!</span>
        </div>
        <div v-else class="alert alert-success border-0 rounded-4 d-flex align-items-center gap-2 mb-3 small fw-medium">
          <i class="bi bi-patch-check-fill fs-5"></i>
          <span>You unlocked <strong>FREE Delivery</strong> on this order!</span>
        </div>

        <div v-if="summary.stock_issues && summary.stock_issues.length" class="alert alert-danger rounded-4 small">
          <div v-for="issue in summary.stock_issues" :key="issue">{{ issue }}</div>
        </div>

        <div class="bg-white border rounded-4 shadow-sm overflow-hidden">
          <div
            v-for="item in cart.items"
            :key="item.id"
            class="p-3 border-bottom d-flex flex-wrap align-items-center justify-content-between gap-3"
          >
            <div class="d-flex align-items-center gap-3">
              <img
                :src="item.product.image_url"
                :alt="item.product.name"
                class="rounded-3 border"
                style="width: 68px; height: 68px; object-fit: cover;"
              />
              <div>
                <router-link :to="`/products/${item.product.slug}`" class="fw-bold text-dark text-decoration-none">
                  {{ item.product.name }}
                </router-link>
                <div class="small text-muted">{{ item.product.unit }} &bull; &#8377;{{ item.product.selling_price }} each</div>
              </div>
            </div>

            <div class="d-flex align-items-center gap-3">
              <div class="dks-qty-pill">
                <button @click="updateQty(item, item.quantity - 1)">&minus;</button>
                <span class="px-2 small">{{ item.quantity }}</span>
                <button :disabled="item.quantity >= item.product.stock_quantity" @click="updateQty(item, item.quantity + 1)">+</button>
              </div>
              <div class="fw-bold text-end" style="min-width: 72px;">&#8377;{{ item.line_total.toFixed(2) }}</div>
              <button class="btn btn-sm btn-outline-danger border-0" title="Remove" @click="removeItem(item.id)">
                <i class="bi bi-trash"></i>
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Summary & Coupon -->
      <div class="col-lg-4">
        <div class="bg-white border rounded-4 p-4 shadow-sm mb-3">
          <h6 class="fw-bold mb-3"><i class="bi bi-ticket-perforated text-success me-1"></i>Apply Coupon</h6>
          <div v-if="summary.coupon_code" class="d-flex justify-content-between align-items-center bg-success-subtle text-success rounded-3 p-2 px-3">
            <span class="fw-bold small"><i class="bi bi-check-circle me-1"></i>{{ summary.coupon_code }} applied</span>
            <button class="btn btn-sm btn-link text-danger p-0" @click="$store.dispatch('removeCoupon')">Remove</button>
          </div>
          <form v-else class="input-group" @submit.prevent="applyCoupon">
            <input v-model.trim="couponInput" type="text" class="form-control text-uppercase" placeholder="e.g. WELCOME10" />
            <button class="btn btn-dks-primary" type="submit" :disabled="!couponInput || applyingCoupon">Apply</button>
          </form>
          <div v-if="couponError" class="text-danger small mt-2">{{ couponError }}</div>
        </div>

        <div class="bg-white border rounded-4 p-4 shadow-sm">
          <h6 class="fw-bold mb-3">Bill Details</h6>
          <div class="d-flex justify-content-between small mb-2">
            <span class="text-muted">Items Subtotal ({{ summary.item_count }} items)</span>
            <span>&#8377;{{ summary.subtotal.toFixed(2) }}</span>
          </div>
          <div v-if="summary.coupon_discount > 0" class="d-flex justify-content-between small mb-2 text-success">
            <span>Coupon Discount ({{ summary.coupon_code }})</span>
            <span>- &#8377;{{ summary.coupon_discount.toFixed(2) }}</span>
          </div>
          <div class="d-flex justify-content-between small mb-2">
            <span class="text-muted">Delivery Charge</span>
            <span :class="summary.delivery_charge === 0 ? 'text-success fw-semibold' : ''">
              {{ summary.delivery_charge === 0 ? 'FREE' : `₹${summary.delivery_charge.toFixed(2)}` }}
            </span>
          </div>
          <hr />
          <div class="d-flex justify-content-between fw-bold fs-5 mb-3">
            <span>Grand Total</span>
            <span class="text-success">&#8377;{{ summary.total_amount.toFixed(2) }}</span>
          </div>

          <div v-if="summary.total_savings > 0" class="bg-success-subtle text-success rounded-3 p-2 text-center small fw-semibold mb-3">
            You are saving &#8377;{{ summary.total_savings.toFixed(2) }} on this order!
          </div>

          <div v-if="!summary.meets_minimum_order" class="alert alert-warning small py-2 mb-3">
            Minimum order amount is <strong>&#8377;{{ summary.min_order_amount }}</strong>.
          </div>

          <router-link
            to="/checkout"
            class="btn btn-dks-primary btn-lg w-100"
            :class="{ disabled: !summary.meets_minimum_order || (summary.stock_issues && summary.stock_issues.length) }"
          >
            Proceed to Checkout <i class="bi bi-arrow-right ms-1"></i>
          </router-link>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { mapState } from 'vuex'

export default {
  name: 'CartView',
  data() {
    return {
      couponInput: '',
      couponError: '',
      applyingCoupon: false
    }
  },
  computed: {
    ...mapState(['cart']),
    summary() {
      return this.cart.summary || {}
    }
  },
  methods: {
    updateQty(item, qty) {
      this.$store.dispatch('updateCartItem', { itemId: item.id, quantity: qty })
    },
    removeItem(id) {
      this.$store.dispatch('removeCartItem', id)
    },
    async applyCoupon() {
      this.couponError = ''
      this.applyingCoupon = true
      try {
        await this.$store.dispatch('applyCoupon', this.couponInput)
        this.couponInput = ''
      } catch (err) {
        this.couponError = err.message
      } finally {
        this.applyingCoupon = false
      }
    }
  }
}
</script>

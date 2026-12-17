<template>
  <div class="container py-4">
    <h1 class="h3 fw-bold mb-4"><i class="bi bi-bag-check text-success me-2"></i>Checkout</h1>

    <div v-if="placedOrder" class="bg-white border rounded-4 p-5 text-center shadow-sm mx-auto" style="max-width: 640px;">
      <div class="rounded-circle bg-success-subtle text-success d-inline-flex align-items-center justify-content-center mb-3" style="width: 72px; height: 72px;">
        <i class="bi bi-check-lg display-5"></i>
      </div>
      <h2 class="h3 fw-bold text-success">Order Placed Successfully!</h2>
      <p class="text-muted">Thank you for shopping with Deepak Kirana Store. Your order confirmation is on its way.</p>
      <div class="bg-light rounded-3 p-3 my-4 text-start small">
        <div><strong>Order Number:</strong> {{ placedOrder.order_number }}</div>
        <div><strong>Total Payable ({{ placedOrder.payment_method }}):</strong> &#8377;{{ placedOrder.total_amount.toFixed(2) }}</div>
        <div><strong>Delivery Address:</strong> {{ placedOrder.delivery_address }} - {{ placedOrder.pincode }}</div>
      </div>
      <div class="d-flex justify-content-center gap-3">
        <router-link
          :to="`/orders/${placedOrder.order_number}?phone=${encodeURIComponent(placedOrder.customer_phone)}`"
          class="btn btn-dks-primary px-4"
        >
          Track Order
        </router-link>
        <router-link to="/products" class="btn btn-outline-success px-4">Continue Shopping</router-link>
      </div>
    </div>

    <div v-else-if="!cart.items || !cart.items.length" class="bg-white border rounded-4 p-5 text-center">
      <h5>Your cart is empty</h5>
      <router-link to="/products" class="btn btn-dks-primary mt-2">Shop Now</router-link>
    </div>

    <div v-else class="row g-4">
      <div class="col-lg-8">
        <form class="bg-white border rounded-4 p-4 shadow-sm" @submit.prevent="submitOrder">
          <h5 class="fw-bold mb-3">Delivery Details</h5>

          <div v-if="errorMsg" class="alert alert-danger small">{{ errorMsg }}</div>

          <div class="row g-3">
            <div class="col-md-6">
              <label class="form-label small fw-semibold">Full Name *</label>
              <input v-model.trim="form.customer_name" type="text" class="form-control" required />
            </div>
            <div class="col-md-6">
              <label class="form-label small fw-semibold">Mobile Number *</label>
              <input v-model.trim="form.customer_phone" type="tel" class="form-control" placeholder="10-digit mobile number" required />
            </div>
            <div class="col-md-6">
              <label class="form-label small fw-semibold">Email (for order updates)</label>
              <input v-model.trim="form.customer_email" type="email" class="form-control" placeholder="optional@email.com" />
            </div>
            <div class="col-md-6">
              <label class="form-label small fw-semibold">Pincode *</label>
              <input v-model.trim="form.pincode" type="text" maxlength="6" class="form-control" placeholder="6-digit pincode" required />
            </div>
            <div class="col-12">
              <label class="form-label small fw-semibold">Complete Delivery Address *</label>
              <textarea v-model.trim="form.delivery_address" rows="2" class="form-control" placeholder="House/Flat No., Street, Colony, Sector" required></textarea>
            </div>
            <div class="col-md-6">
              <label class="form-label small fw-semibold">Landmark</label>
              <input v-model.trim="form.landmark" type="text" class="form-control" placeholder="Near temple, school, park..." />
            </div>
            <div class="col-md-6">
              <label class="form-label small fw-semibold">Delivery Instructions</label>
              <input v-model.trim="form.delivery_instructions" type="text" class="form-control" placeholder="Call on arrival, leave at gate..." />
            </div>
          </div>

          <hr class="my-4" />
          <h5 class="fw-bold mb-3">Payment Method</h5>
          <div class="border border-success bg-success-subtle rounded-3 p-3 d-flex align-items-center gap-3">
            <input id="codRadio" v-model="form.payment_method" type="radio" value="COD" class="form-check-input mt-0" />
            <label for="codRadio" class="mb-0">
              <div class="fw-bold text-success">Cash on Delivery (COD)</div>
              <div class="small text-muted">Pay via cash or UPI to our delivery partner when your groceries arrive.</div>
            </label>
          </div>

          <button type="submit" class="btn btn-dks-primary btn-lg w-100 mt-4" :disabled="submitting">
            <span v-if="submitting" class="spinner-border spinner-border-sm me-2"></span>
            Place Order &bull; &#8377;{{ summary.total_amount.toFixed(2) }}
          </button>
        </form>
      </div>

      <div class="col-lg-4">
        <div class="bg-white border rounded-4 p-4 shadow-sm">
          <h6 class="fw-bold mb-3">Order Summary ({{ summary.item_count }} items)</h6>
          <div class="d-grid gap-2 mb-3" style="max-height: 260px; overflow-y: auto;">
            <div v-for="item in cart.items" :key="item.id" class="d-flex justify-content-between small">
              <span class="text-truncate me-2">{{ item.product.name }} &times; {{ item.quantity }}</span>
              <span class="fw-semibold">&#8377;{{ item.line_total.toFixed(2) }}</span>
            </div>
          </div>
          <hr />
          <div class="d-flex justify-content-between small mb-1">
            <span class="text-muted">Subtotal</span><span>&#8377;{{ summary.subtotal.toFixed(2) }}</span>
          </div>
          <div v-if="summary.coupon_discount > 0" class="d-flex justify-content-between small mb-1 text-success">
            <span>Discount</span><span>- &#8377;{{ summary.coupon_discount.toFixed(2) }}</span>
          </div>
          <div class="d-flex justify-content-between small mb-2">
            <span class="text-muted">Delivery</span>
            <span>{{ summary.delivery_charge === 0 ? 'FREE' : `₹${summary.delivery_charge.toFixed(2)}` }}</span>
          </div>
          <div class="d-flex justify-content-between fw-bold fs-5 pt-2 border-top">
            <span>Total</span><span class="text-success">&#8377;{{ summary.total_amount.toFixed(2) }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { mapGetters, mapState } from 'vuex'
import api from '@/services/api'

export default {
  name: 'CheckoutView',
  data() {
    return {
      submitting: false,
      errorMsg: '',
      placedOrder: null,
      idempotencyKey: 'chk_' + Date.now() + '_' + Math.random().toString(36).slice(2, 10),
      form: {
        customer_name: '',
        customer_phone: '',
        customer_email: '',
        delivery_address: '',
        landmark: '',
        pincode: '',
        delivery_instructions: '',
        payment_method: 'COD'
      }
    }
  },
  computed: {
    ...mapState(['cart']),
    ...mapGetters(['currentUser']),
    summary() {
      return this.cart.summary || { total_amount: 0, subtotal: 0, delivery_charge: 0, item_count: 0 }
    }
  },
  created() {
    if (this.currentUser) {
      this.form.customer_name = this.currentUser.name || ''
      this.form.customer_phone = this.currentUser.phone || ''
      this.form.customer_email = this.currentUser.email || ''
    }
  },
  methods: {
    async submitOrder() {
      this.errorMsg = ''
      this.submitting = true
      try {
        const res = await api.post(
          '/checkout',
          { ...this.form, idempotency_key: this.idempotencyKey },
          { headers: { 'X-Idempotency-Key': this.idempotencyKey } }
        )
        this.placedOrder = res.data.data
        await this.$store.dispatch('fetchCart')
        this.$store.dispatch('notify', { message: `Order ${this.placedOrder.order_number} confirmed!` })
      } catch (err) {
        this.errorMsg = err.message
      } finally {
        this.submitting = false
      }
    }
  }
}
</script>

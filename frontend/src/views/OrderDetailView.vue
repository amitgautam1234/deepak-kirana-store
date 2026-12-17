<template>
  <div class="container py-4">
    <div v-if="loading" class="text-center py-5">
      <div class="spinner-border text-success"></div>
    </div>

    <div v-else-if="!order" class="bg-white border rounded-4 p-5 text-center">
      <h5>Order not found or access denied</h5>
      <router-link to="/orders" class="btn btn-dks-primary mt-2">Back to My Orders</router-link>
    </div>

    <div v-else class="bg-white border rounded-4 p-4 shadow-sm">
      <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 pb-3 border-bottom mb-4">
        <div>
          <h1 class="h4 fw-bold mb-1">Order {{ order.order_number }}</h1>
          <div class="small text-muted">Placed on {{ formatDate(order.created_at) }}</div>
        </div>
        <span class="badge rounded-pill px-3 py-2 fs-6" :class="`status-${order.status.split(' ')[0]}`">
          {{ order.status }}
        </span>
      </div>

      <!-- Status Progress Bar -->
      <div v-if="order.status !== 'Cancelled'" class="row g-2 text-center mb-4">
        <div class="col" v-for="(step, idx) in steps" :key="step">
          <div
            class="p-2 rounded-3 small fw-semibold"
            :class="idx <= currentStepIndex ? 'bg-success text-white' : 'bg-light text-muted'"
          >
            {{ idx + 1 }}. {{ step }}
          </div>
        </div>
      </div>
      <div v-else class="alert alert-danger small mb-4">
        <strong>Cancelled:</strong> {{ order.cancel_reason || 'Order was cancelled.' }}
      </div>

      <div class="row g-4">
        <div class="col-md-7">
          <h6 class="fw-bold mb-3">Ordered Items</h6>
          <div class="table-responsive">
            <table class="table table-sm align-middle">
              <thead class="table-light">
                <tr>
                  <th>Product</th>
                  <th class="text-center">Qty</th>
                  <th class="text-end">Price</th>
                  <th class="text-end">Total</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in order.items" :key="item.id">
                  <td>
                    <div class="fw-semibold">{{ item.product_name }}</div>
                    <small class="text-muted">{{ item.unit }}</small>
                  </td>
                  <td class="text-center">{{ item.quantity }}</td>
                  <td class="text-end">&#8377;{{ item.unit_selling_price.toFixed(2) }}</td>
                  <td class="text-end fw-semibold">&#8377;{{ item.line_total.toFixed(2) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div class="col-md-5">
          <div class="bg-light rounded-4 p-3 mb-3 small">
            <h6 class="fw-bold mb-2">Delivery Address</h6>
            <div class="fw-semibold">{{ order.customer_name }} ({{ order.customer_phone }})</div>
            <div>{{ order.delivery_address }}</div>
            <div v-if="order.landmark">Landmark: {{ order.landmark }}</div>
            <div>Pincode: {{ order.pincode }}</div>
            <div v-if="order.delivery_instructions" class="text-muted mt-1">
              Note: {{ order.delivery_instructions }}
            </div>
          </div>

          <div class="bg-light rounded-4 p-3 small">
            <h6 class="fw-bold mb-2">Payment Summary ({{ order.payment_method }})</h6>
            <div class="d-flex justify-content-between mb-1"><span>Subtotal</span><span>&#8377;{{ order.subtotal.toFixed(2) }}</span></div>
            <div v-if="order.discount_amount > 0" class="d-flex justify-content-between mb-1 text-success">
              <span>Discount</span><span>- &#8377;{{ order.discount_amount.toFixed(2) }}</span>
            </div>
            <div class="d-flex justify-content-between mb-2"><span>Delivery</span><span>&#8377;{{ order.delivery_charge.toFixed(2) }}</span></div>
            <div class="d-flex justify-content-between fw-bold fs-6 border-top pt-2">
              <span>Grand Total</span><span class="text-success">&#8377;{{ order.total_amount.toFixed(2) }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import api from '@/services/api'

export default {
  name: 'OrderDetailView',
  data() {
    return {
      loading: true,
      order: null,
      steps: ['Pending', 'Confirmed', 'Preparing', 'Out for Delivery', 'Delivered']
    }
  },
  computed: {
    currentStepIndex() {
      return this.order ? this.steps.indexOf(this.order.status) : -1
    }
  },
  async created() {
    try {
      const phone = this.$route.query.phone
      const res = await api.get(`/orders/${this.$route.params.orderRef}`, {
        params: phone ? { phone } : {}
      })
      this.order = res.data.data
    } catch (e) {
      this.order = null
    } finally {
      this.loading = false
    }
  },
  methods: {
    formatDate(iso) {
      return iso ? new Date(iso).toLocaleString('en-IN') : ''
    }
  }
}
</script>

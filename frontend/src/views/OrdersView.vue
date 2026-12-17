<template>
  <div class="container py-4">
    <h1 class="h3 fw-bold mb-4"><i class="bi bi-bag-check text-success me-2"></i>My Orders</h1>

    <div v-if="loading" class="text-center py-5">
      <div class="spinner-border text-success"></div>
    </div>

    <div v-else-if="!orders.length" class="bg-white border rounded-4 p-5 text-center shadow-sm">
      <i class="bi bi-receipt display-4 text-muted"></i>
      <h5 class="mt-3 fw-bold">No orders yet</h5>
      <p class="text-muted small">Once you place an order, you can track its live delivery status here.</p>
      <router-link to="/products" class="btn btn-dks-primary px-4">Start Shopping</router-link>
    </div>

    <div v-else class="d-grid gap-3">
      <div v-for="o in orders" :key="o.id" class="bg-white border rounded-4 p-4 shadow-sm">
        <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 pb-3 border-bottom">
          <div>
            <div class="fw-bold">{{ o.order_number }}</div>
            <div class="small text-muted">{{ formatDate(o.created_at) }} &bull; {{ o.item_count }} item(s)</div>
          </div>
          <div class="d-flex align-items-center gap-3">
            <span class="badge rounded-pill px-3 py-2" :class="`status-${o.status.split(' ')[0]}`">
              {{ o.status }}
            </span>
            <span class="fw-bold fs-5 text-success">&#8377;{{ o.total_amount.toFixed(2) }}</span>
          </div>
        </div>
        <div class="pt-3 d-flex flex-wrap justify-content-between align-items-center gap-2">
          <div class="small text-secondary">
            <i class="bi bi-geo-alt me-1"></i>{{ o.delivery_address }} - {{ o.pincode }}
          </div>
          <div class="d-flex gap-2">
            <router-link :to="`/orders/${o.order_number}`" class="btn btn-sm btn-outline-success">
              View Details &amp; Track
            </router-link>
            <button
              v-if="o.can_customer_cancel"
              class="btn btn-sm btn-outline-danger"
              @click="cancelOrder(o)"
            >
              Cancel Order
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import api from '@/services/api'

export default {
  name: 'OrdersView',
  data() {
    return { loading: true, orders: [] }
  },
  created() {
    this.loadOrders()
  },
  methods: {
    async loadOrders() {
      this.loading = true
      try {
        const res = await api.get('/orders')
        this.orders = res.data.data || []
      } finally {
        this.loading = false
      }
    },
    formatDate(iso) {
      return iso ? new Date(iso).toLocaleString('en-IN') : ''
    },
    async cancelOrder(order) {
      if (!confirm(`Cancel order ${order.order_number}? Stock will be restored automatically.`)) return
      try {
        await api.post(`/orders/${order.id}/cancel`, { reason: 'Cancelled by customer' })
        this.$store.dispatch('notify', { message: `Order ${order.order_number} cancelled.`, type: 'info' })
        this.loadOrders()
      } catch (err) {
        this.$store.dispatch('notify', { message: err.message, type: 'danger' })
      }
    }
  }
}
</script>

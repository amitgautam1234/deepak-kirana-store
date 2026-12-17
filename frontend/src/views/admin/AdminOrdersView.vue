<template>
  <div>
    <h1 class="h4 fw-bold mb-1">Order Management</h1>
    <p class="text-muted small mb-4">Confirm orders, update delivery stages, or cancel with automatic stock restoration</p>

    <!-- Filters -->
    <div class="bg-white border rounded-4 p-3 mb-3 shadow-sm d-flex flex-wrap gap-2">
      <input v-model.trim="q" type="search" class="form-control form-control-sm" style="max-width: 240px;" placeholder="Order #, name, phone..." @keyup.enter="loadOrders" />
      <select v-model="statusFilter" class="form-select form-select-sm" style="width: auto;" @change="loadOrders">
        <option value="">All Statuses</option>
        <option v-for="s in statuses" :key="s" :value="s">{{ s }}</option>
      </select>
      <input v-model="dateFrom" type="date" class="form-control form-control-sm" style="width: auto;" @change="loadOrders" />
      <input v-model="dateTo" type="date" class="form-control form-control-sm" style="width: auto;" @change="loadOrders" />
      <button class="btn btn-sm btn-dks-primary ms-auto" @click="loadOrders">Apply</button>
    </div>

    <div class="bg-white border rounded-4 shadow-sm overflow-hidden">
      <div class="table-responsive">
        <table class="table table-hover align-middle small mb-0">
          <thead class="table-light">
            <tr>
              <th>Order #</th>
              <th>Customer</th>
              <th>Delivery Address</th>
              <th>Status</th>
              <th class="text-end">Total</th>
              <th class="text-end">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="!orders.length">
              <td colspan="6" class="text-center text-muted py-4">No orders found.</td>
            </tr>
            <tr v-for="o in orders" :key="o.id">
              <td>
                <div class="fw-bold">{{ o.order_number }}</div>
                <div class="text-muted" style="font-size: 0.72rem;">{{ formatDate(o.created_at) }}</div>
              </td>
              <td>
                <div class="fw-semibold">{{ o.customer_name }}</div>
                <div class="text-muted">{{ o.customer_phone }}</div>
              </td>
              <td style="max-width: 240px;">
                <div class="text-truncate">{{ o.delivery_address }}</div>
                <small class="text-muted">PIN: {{ o.pincode }}</small>
              </td>
              <td>
                <span class="badge rounded-pill" :class="`status-${o.status.split(' ')[0]}`">{{ o.status }}</span>
              </td>
              <td class="text-end fw-bold">&#8377;{{ o.total_amount.toFixed(2) }}</td>
              <td class="text-end">
                <button class="btn btn-sm btn-outline-success" @click="selectedOrder = o">Manage</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Order Details & Status Modal -->
    <div v-if="selectedOrder" class="modal d-block" style="background: rgba(0,0,0,0.45);">
      <div class="modal-dialog modal-lg modal-dialog-scrollable">
        <div class="modal-content rounded-4">
          <div class="modal-header">
            <h5 class="modal-title fw-bold">Order {{ selectedOrder.order_number }}</h5>
            <button type="button" class="btn-close" @click="selectedOrder = null"></button>
          </div>
          <div class="modal-body small">
            <div class="row g-3 mb-3">
              <div class="col-md-6">
                <strong>Customer:</strong> {{ selectedOrder.customer_name }} ({{ selectedOrder.customer_phone }})<br />
                <strong>Email:</strong> {{ selectedOrder.customer_email || 'N/A' }}
              </div>
              <div class="col-md-6">
                <strong>Address:</strong> {{ selectedOrder.delivery_address }}<br />
                <strong>Landmark / PIN:</strong> {{ selectedOrder.landmark || '-' }} / {{ selectedOrder.pincode }}
              </div>
            </div>

            <table class="table table-sm table-bordered">
              <thead class="table-light">
                <tr><th>Item</th><th>Qty</th><th class="text-end">Unit Price</th><th class="text-end">Total</th></tr>
              </thead>
              <tbody>
                <tr v-for="item in selectedOrder.items" :key="item.id">
                  <td>{{ item.product_name }} ({{ item.unit }})</td>
                  <td>{{ item.quantity }}</td>
                  <td class="text-end">&#8377;{{ item.unit_selling_price.toFixed(2) }}</td>
                  <td class="text-end">&#8377;{{ item.line_total.toFixed(2) }}</td>
                </tr>
              </tbody>
            </table>

            <div class="d-flex justify-content-between fw-bold fs-6 mb-3">
              <span>Grand Total ({{ selectedOrder.payment_method }})</span>
              <span class="text-success">&#8377;{{ selectedOrder.total_amount.toFixed(2) }}</span>
            </div>

            <div v-if="selectedOrder.allowed_next_statuses && selectedOrder.allowed_next_statuses.length" class="border-top pt-3">
              <div class="fw-bold mb-2">Update Order Status:</div>
              <div class="d-flex flex-wrap gap-2">
                <button
                  v-for="nextSt in selectedOrder.allowed_next_statuses"
                  :key="nextSt"
                  class="btn btn-sm"
                  :class="nextSt === 'Cancelled' ? 'btn-danger' : 'btn-dks-primary'"
                  @click="changeStatus(selectedOrder, nextSt)"
                >
                  Mark as {{ nextSt }}
                </button>
              </div>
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
  name: 'AdminOrdersView',
  data() {
    return {
      orders: [],
      q: '',
      statusFilter: '',
      dateFrom: '',
      dateTo: '',
      selectedOrder: null,
      statuses: ['Pending', 'Confirmed', 'Preparing', 'Out for Delivery', 'Delivered', 'Cancelled']
    }
  },
  created() {
    this.loadOrders()
  },
  methods: {
    async loadOrders() {
      const params = { per_page: 50 }
      if (this.q) params.q = this.q
      if (this.statusFilter) params.status = this.statusFilter
      if (this.dateFrom) params.date_from = this.dateFrom
      if (this.dateTo) params.date_to = this.dateTo
      const res = await api.get('/admin/orders', { params })
      this.orders = res.data.data || []
    },
    formatDate(iso) {
      return iso ? new Date(iso).toLocaleString('en-IN') : ''
    },
    async changeStatus(order, newStatus) {
      let reason = ''
      if (newStatus === 'Cancelled') {
        reason = prompt('Cancellation reason:', 'Cancelled by store') || 'Cancelled by store'
      }
      try {
        const res = await api.patch(`/admin/orders/${order.id}/status`, { status: newStatus, reason })
        this.selectedOrder = res.data.data
        this.$store.dispatch('notify', { message: `Order updated to ${newStatus}!` })
        this.loadOrders()
      } catch (err) {
        this.$store.dispatch('notify', { message: err.message, type: 'danger' })
      }
    }
  }
}
</script>

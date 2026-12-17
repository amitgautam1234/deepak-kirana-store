<template>
  <div>
    <h1 class="h4 fw-bold mb-1">Customer Management</h1>
    <p class="text-muted small mb-4">View registered customers, order history, and account status</p>

    <div class="bg-white border rounded-4 p-3 mb-3 shadow-sm d-flex gap-2">
      <input v-model.trim="q" type="search" class="form-control form-control-sm" style="max-width: 280px;" placeholder="Search name, email, phone..." @keyup.enter="loadCustomers" />
      <button class="btn btn-sm btn-dks-primary" @click="loadCustomers">Search</button>
    </div>

    <div class="bg-white border rounded-4 shadow-sm overflow-hidden">
      <div class="table-responsive">
        <table class="table table-hover align-middle small mb-0">
          <thead class="table-light">
            <tr>
              <th>Customer</th>
              <th>Contact</th>
              <th>Orders</th>
              <th>Total Spent</th>
              <th>Status</th>
              <th class="text-end">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="c in customers" :key="c.id">
              <td class="fw-bold">{{ c.name }}</td>
              <td>
                <div>{{ c.email }}</div>
                <small class="text-muted">{{ c.phone || 'N/A' }}</small>
              </td>
              <td>{{ c.total_orders }}</td>
              <td class="fw-semibold text-success">&#8377;{{ Number(c.total_spent || 0).toFixed(2) }}</td>
              <td>
                <span class="badge" :class="c.is_active ? 'bg-success' : 'bg-danger'">
                  {{ c.is_active ? 'Active' : 'Disabled' }}
                </span>
              </td>
              <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" @click="viewCustomer(c.id)">History</button>
                <button class="btn btn-sm" :class="c.is_active ? 'btn-outline-danger' : 'btn-outline-success'" @click="toggleActive(c)">
                  {{ c.is_active ? 'Disable' : 'Activate' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Customer Detail Modal -->
    <div v-if="detail" class="modal d-block" style="background: rgba(0,0,0,0.45);">
      <div class="modal-dialog modal-lg modal-dialog-scrollable">
        <div class="modal-content rounded-4">
          <div class="modal-header">
            <h5 class="modal-title fw-bold">{{ detail.name }} — Order History</h5>
            <button type="button" class="btn-close" @click="detail = null"></button>
          </div>
          <div class="modal-body small">
            <p><strong>Email:</strong> {{ detail.email }} | <strong>Phone:</strong> {{ detail.phone || 'N/A' }}</p>
            <div v-if="!detail.orders || !detail.orders.length" class="text-muted">No orders placed by this customer yet.</div>
            <div v-for="o in detail.orders" :key="o.id" class="border rounded-3 p-3 mb-2 d-flex justify-content-between align-items-center">
              <div>
                <div class="fw-bold">{{ o.order_number }}</div>
                <div class="text-muted">{{ o.status }} &bull; {{ o.item_count }} item(s)</div>
              </div>
              <div class="fw-bold text-success">&#8377;{{ o.total_amount.toFixed(2) }}</div>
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
  name: 'AdminCustomersView',
  data() {
    return { customers: [], q: '', detail: null }
  },
  created() {
    this.loadCustomers()
  },
  methods: {
    async loadCustomers() {
      const res = await api.get('/admin/customers', { params: this.q ? { q: this.q } : {} })
      this.customers = res.data.data || []
    },
    async viewCustomer(id) {
      const res = await api.get(`/admin/customers/${id}`)
      this.detail = res.data.data
    },
    async toggleActive(c) {
      await api.patch(`/admin/customers/${c.id}/status`, { is_active: !c.is_active })
      this.$store.dispatch('notify', { message: 'Customer account status updated.' })
      this.loadCustomers()
    }
  }
}
</script>

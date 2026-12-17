<template>
  <div>
    <div class="d-flex flex-wrap justify-content-between align-items-center mb-4 gap-2">
      <div>
        <h1 class="h4 fw-bold mb-0">Dashboard Overview</h1>
        <small class="text-muted">Live store performance for Deepak Kirana Store</small>
      </div>
      <button class="btn btn-sm btn-dks-primary" @click="loadDashboard">
        <i class="bi bi-arrow-clockwise me-1"></i>Refresh
      </button>
    </div>

    <div v-if="loading" class="text-center py-5">
      <div class="spinner-border text-success"></div>
    </div>

    <div v-else>
      <!-- KPI Cards -->
      <div class="row g-3 mb-4">
        <div class="col-6 col-xl-3" v-for="card in kpiCards" :key="card.label">
          <div class="bg-white border rounded-4 p-3 shadow-sm h-100">
            <div class="d-flex justify-content-between align-items-start">
              <div>
                <div class="text-muted small">{{ card.label }}</div>
                <div class="h4 fw-bold mb-0 mt-1" :class="card.colorClass">{{ card.value }}</div>
              </div>
              <span class="rounded-3 p-2 fs-5" :class="card.badgeClass"><i :class="card.icon"></i></span>
            </div>
            <div class="small text-muted mt-2">{{ card.sub }}</div>
          </div>
        </div>
      </div>

      <div class="row g-4 mb-4">
        <!-- 7-Day Revenue Bar Chart -->
        <div class="col-lg-8">
          <div class="bg-white border rounded-4 p-4 shadow-sm h-100">
            <h6 class="fw-bold mb-3">7-Day Sales Revenue (&#8377;)</h6>
            <div class="d-flex align-items-end justify-content-between gap-2 pt-3" style="height: 220px;">
              <div
                v-for="pt in salesChart"
                :key="pt.iso_date"
                class="flex-grow-1 d-flex flex-column align-items-center h-100 justify-content-end"
              >
                <small class="text-muted mb-1" style="font-size: 0.7rem;">&#8377;{{ pt.revenue.toFixed(0) }}</small>
                <div
                  class="w-100 rounded-top bg-success"
                  :style="{ height: barHeight(pt.revenue) + '%', minHeight: '6px', maxWidth: '48px' }"
                  :title="`${pt.date}: ₹${pt.revenue} (${pt.orders} orders)`"
                ></div>
                <small class="text-secondary mt-2" style="font-size: 0.72rem;">{{ pt.date }}</small>
              </div>
            </div>
          </div>
        </div>

        <!-- Low Stock Products -->
        <div class="col-lg-4">
          <div class="bg-white border rounded-4 p-4 shadow-sm h-100">
            <div class="d-flex justify-content-between align-items-center mb-3">
              <h6 class="fw-bold mb-0 text-danger"><i class="bi bi-exclamation-triangle me-1"></i>Low Stock Alerts</h6>
              <router-link to="/admin/products" class="small text-success text-decoration-none">Manage</router-link>
            </div>
            <div v-if="!lowStock.length" class="text-muted small">All products are well stocked!</div>
            <div v-else class="d-grid gap-2">
              <div
                v-for="p in lowStock"
                :key="p.id"
                class="d-flex justify-content-between align-items-center p-2 bg-light rounded-3 small"
              >
                <div class="text-truncate me-2">
                  <div class="fw-semibold text-truncate">{{ p.name }}</div>
                  <div class="text-muted" style="font-size: 0.72rem;">{{ p.unit }}</div>
                </div>
                <span class="badge bg-danger">{{ p.stock_quantity }} left</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Recent Orders -->
      <div class="bg-white border rounded-4 p-4 shadow-sm">
        <div class="d-flex justify-content-between align-items-center mb-3">
          <h6 class="fw-bold mb-0">Recent Orders</h6>
          <router-link to="/admin/orders" class="small text-success text-decoration-none">View All Orders &rarr;</router-link>
        </div>
        <div v-if="!recentOrders.length" class="text-muted small">No orders placed yet.</div>
        <div v-else class="table-responsive">
          <table class="table table-hover align-middle small mb-0">
            <thead class="table-light">
              <tr>
                <th>Order #</th>
                <th>Customer</th>
                <th>Phone</th>
                <th>Status</th>
                <th class="text-end">Total</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="o in recentOrders" :key="o.id">
                <td class="fw-bold">{{ o.order_number }}</td>
                <td>{{ o.customer_name }}</td>
                <td>{{ o.customer_phone }}</td>
                <td><span class="badge rounded-pill" :class="`status-${o.status.split(' ')[0]}`">{{ o.status }}</span></td>
                <td class="text-end fw-semibold">&#8377;{{ o.total_amount.toFixed(2) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import api from '@/services/api'

export default {
  name: 'AdminDashboardView',
  data() {
    return {
      loading: true,
      metrics: {},
      lowStock: [],
      recentOrders: [],
      salesChart: []
    }
  },
  computed: {
    kpiCards() {
      const m = this.metrics
      return [
        {
          label: 'Total Revenue',
          value: `₹${Number(m.total_revenue || 0).toFixed(0)}`,
          sub: `Today: ₹${Number(m.todays_revenue || 0).toFixed(0)}`,
          icon: 'bi bi-currency-rupee',
          colorClass: 'text-success',
          badgeClass: 'bg-success-subtle text-success'
        },
        {
          label: 'Total Orders',
          value: m.total_orders || 0,
          sub: `Today: ${m.todays_orders || 0} orders`,
          icon: 'bi bi-bag-check',
          colorClass: 'text-dark',
          badgeClass: 'bg-primary-subtle text-primary'
        },
        {
          label: 'Pending Orders',
          value: m.pending_orders || 0,
          sub: 'Awaiting confirmation',
          icon: 'bi bi-hourglass-split',
          colorClass: 'text-warning',
          badgeClass: 'bg-warning-subtle text-warning'
        },
        {
          label: 'Customers & Stock',
          value: m.total_customers || 0,
          sub: `${m.low_stock_count || 0} low-stock products`,
          icon: 'bi bi-people',
          colorClass: 'text-dark',
          badgeClass: 'bg-info-subtle text-info'
        }
      ]
    },
    maxRevenue() {
      return Math.max(...this.salesChart.map((p) => p.revenue), 100)
    }
  },
  created() {
    this.loadDashboard()
  },
  methods: {
    async loadDashboard() {
      this.loading = true
      try {
        const res = await api.get('/admin/dashboard')
        const d = res.data.data
        this.metrics = d.metrics || {}
        this.lowStock = d.low_stock_products || []
        this.recentOrders = d.recent_orders || []
        this.salesChart = d.sales_chart || []
      } finally {
        this.loading = false
      }
    },
    barHeight(val) {
      return Math.round((val / this.maxRevenue) * 85)
    }
  }
}
</script>

<template>
  <div>
    <div class="d-flex flex-wrap justify-content-between align-items-center mb-4 gap-2">
      <div>
        <h1 class="h4 fw-bold mb-0">Sales &amp; Revenue Reports</h1>
        <small class="text-muted">Daily, weekly, and monthly store analytics with CSV export</small>
      </div>
      <div class="d-flex gap-2">
        <div class="btn-group btn-group-sm">
          <button
            v-for="p in ['daily', 'weekly', 'monthly']"
            :key="p"
            class="btn text-capitalize"
            :class="period === p ? 'btn-dks-primary' : 'btn-outline-success'"
            @click="switchPeriod(p)"
          >
            {{ p }}
          </button>
        </div>
        <button class="btn btn-sm btn-dks-yellow" @click="exportCsv">
          <i class="bi bi-download me-1"></i>Export CSV
        </button>
      </div>
    </div>

    <div v-if="report" class="row g-3 mb-4">
      <div class="col-6 col-md-3">
        <div class="bg-white border rounded-4 p-3 shadow-sm">
          <div class="small text-muted">Total Revenue</div>
          <div class="h4 fw-bold text-success mb-0">&#8377;{{ report.summary.total_revenue.toFixed(2) }}</div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="bg-white border rounded-4 p-3 shadow-sm">
          <div class="small text-muted">Total Orders</div>
          <div class="h4 fw-bold mb-0">{{ report.summary.total_orders }}</div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="bg-white border rounded-4 p-3 shadow-sm">
          <div class="small text-muted">Avg. Order Value</div>
          <div class="h4 fw-bold mb-0">&#8377;{{ report.summary.average_order_value.toFixed(2) }}</div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="bg-white border rounded-4 p-3 shadow-sm">
          <div class="small text-muted">Cancelled Orders</div>
          <div class="h4 fw-bold text-danger mb-0">{{ report.summary.cancelled_orders }}</div>
        </div>
      </div>
    </div>

    <div v-if="report" class="bg-white border rounded-4 p-4 shadow-sm">
      <h6 class="fw-bold mb-3">Best-Selling Products ({{ period }})</h6>
      <div v-if="!report.best_selling_products.length" class="text-muted small">No sales recorded in this period yet.</div>
      <div v-else class="table-responsive">
        <table class="table table-sm align-middle small mb-0">
          <thead class="table-light">
            <tr>
              <th>Product</th>
              <th>Unit</th>
              <th class="text-center">Units Sold</th>
              <th class="text-end">Revenue</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="bp in report.best_selling_products" :key="bp.product_name">
              <td class="fw-semibold">{{ bp.product_name }}</td>
              <td>{{ bp.unit }}</td>
              <td class="text-center">{{ bp.units_sold }}</td>
              <td class="text-end fw-bold text-success">&#8377;{{ bp.revenue.toFixed(2) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script>
import api from '@/services/api'

export default {
  name: 'AdminReportsView',
  data() {
    return { period: 'monthly', report: null }
  },
  created() {
    this.loadReport()
  },
  methods: {
    switchPeriod(p) {
      this.period = p
      this.loadReport()
    },
    async loadReport() {
      const res = await api.get('/admin/reports', { params: { period: this.period } })
      this.report = res.data.data
    },
    async exportCsv() {
      const res = await api.get('/admin/reports/export/csv', {
        params: { period: this.period },
        responseType: 'blob'
      })
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const a = document.createElement('a')
      a.href = url
      a.download = `deepak_kirana_sales_${this.period}.csv`
      a.click()
      window.URL.revokeObjectURL(url)
    }
  }
}
</script>

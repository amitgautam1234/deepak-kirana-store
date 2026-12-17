<template>
  <div class="container-fluid p-0">
    <div class="row g-0">
      <!-- Sidebar -->
      <aside class="col-md-3 col-lg-2 dks-admin-sidebar p-3 d-flex flex-column">
        <div class="d-flex align-items-center gap-2 pb-3 mb-3 border-bottom border-success">
          <img
            src="/images/owner-deepak.jpg"
            alt="Deepak"
            class="rounded-circle border border-warning"
            style="width: 40px; height: 40px; object-fit: cover;"
          />
          <div class="lh-sm">
            <div class="fw-bold text-white small">Deepak Kirana</div>
            <div class="text-warning" style="font-size: 0.7rem;">Admin Panel</div>
          </div>
        </div>

        <nav class="nav flex-column flex-grow-1">
          <router-link to="/admin/dashboard" class="nav-link"><i class="bi bi-speedometer2 me-2"></i>Overview</router-link>
          <router-link to="/admin/orders" class="nav-link"><i class="bi bi-bag-check me-2"></i>Orders</router-link>
          <router-link to="/admin/products" class="nav-link"><i class="bi bi-box-seam me-2"></i>Products</router-link>
          <router-link to="/admin/categories" class="nav-link"><i class="bi bi-grid me-2"></i>Categories</router-link>
          <router-link to="/admin/customers" class="nav-link"><i class="bi bi-people me-2"></i>Customers</router-link>
          <router-link to="/admin/reports" class="nav-link"><i class="bi bi-bar-chart-line me-2"></i>Sales Reports</router-link>
        </nav>

        <div class="pt-3 border-top border-success d-grid gap-2">
          <router-link to="/" class="btn btn-sm btn-outline-light">
            <i class="bi bi-shop me-1"></i>View Storefront
          </router-link>
          <button class="btn btn-sm btn-outline-warning" @click="logout">
            <i class="bi bi-box-arrow-right me-1"></i>Logout
          </button>
        </div>
      </aside>

      <!-- Main Admin Content -->
      <div class="col-md-9 col-lg-10 bg-light min-vh-100 p-4">
        <router-view />
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'AdminLayout',
  methods: {
    logout() {
      this.$store.dispatch('logout')
      this.$router.push('/admin/login')
    }
  }
}
</script>

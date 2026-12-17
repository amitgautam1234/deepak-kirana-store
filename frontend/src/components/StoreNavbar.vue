<template>
  <header class="dks-navbar sticky-top">
    <div class="container py-2">
      <div class="d-flex flex-wrap align-items-center justify-content-between gap-2">
        <!-- Brand -->
        <router-link to="/" class="d-flex align-items-center text-decoration-none text-dark gap-2">
          <span class="dks-logo-badge">DK</span>
          <div class="lh-sm">
            <div class="fw-bold fs-5 brand-font text-success">Deepak Kirana Store</div>
            <div class="text-muted" style="font-size: 0.72rem;">
              <i class="bi bi-lightning-charge-fill text-warning"></i>
              Fresh Groceries in 30 mins
            </div>
          </div>
        </router-link>

        <!-- Search Bar -->
        <form
          class="dks-search-box d-flex align-items-center px-3 py-1 flex-grow-1 mx-lg-4 order-3 order-lg-2"
          style="max-width: 480px; width: 100%;"
          @submit.prevent="submitSearch"
        >
          <i class="bi bi-search text-muted me-2"></i>
          <input
            v-model.trim="searchQuery"
            type="search"
            class="form-control form-control-sm"
            placeholder="Search atta, milk, fruits, dal, spices..."
            aria-label="Search grocery products"
          />
          <button type="submit" class="btn btn-sm btn-dks-primary px-3 ms-2">Search</button>
        </form>

        <!-- Actions -->
        <div class="d-flex align-items-center gap-2 order-2 order-lg-3">
          <router-link to="/products" class="btn btn-sm btn-light fw-semibold d-none d-md-inline-flex align-items-center gap-1">
            <i class="bi bi-grid"></i> Shop
          </router-link>

          <router-link
            to="/cart"
            class="btn btn-sm btn-dks-primary d-inline-flex align-items-center gap-2 px-3 py-2 position-relative"
          >
            <i class="bi bi-cart3 fs-6"></i>
            <span class="d-none d-sm-inline">Cart</span>
            <span v-if="cartCount > 0" class="badge bg-warning text-dark rounded-pill">
              {{ cartCount }}
            </span>
          </router-link>

          <div v-if="isAuthenticated" class="dropdown">
            <button
              class="btn btn-sm btn-outline-success dropdown-toggle fw-semibold py-2"
              type="button"
              data-bs-toggle="dropdown"
            >
              <i class="bi bi-person-circle me-1"></i>
              <span class="d-none d-sm-inline">{{ currentUser.name.split(' ')[0] }}</span>
            </button>
            <ul class="dropdown-menu dropdown-menu-end shadow-sm border-0 mt-2">
              <li v-if="isAdmin">
                <router-link class="dropdown-item fw-semibold text-success" to="/admin/dashboard">
                  <i class="bi bi-speedometer2 me-2"></i>Admin Dashboard
                </router-link>
              </li>
              <li>
                <router-link class="dropdown-item" to="/orders">
                  <i class="bi bi-bag-check me-2"></i>My Orders
                </router-link>
              </li>
              <li>
                <router-link class="dropdown-item" to="/profile">
                  <i class="bi bi-person me-2"></i>My Profile
                </router-link>
              </li>
              <li><hr class="dropdown-divider" /></li>
              <li>
                <button class="dropdown-item text-danger" @click="handleLogout">
                  <i class="bi bi-box-arrow-right me-2"></i>Logout
                </button>
              </li>
            </ul>
          </div>

          <router-link v-else to="/login" class="btn btn-sm btn-outline-success fw-semibold py-2 px-3">
            Login
          </router-link>
        </div>
      </div>
    </div>
  </header>
</template>

<script>
import { mapGetters } from 'vuex'

export default {
  name: 'StoreNavbar',
  data() {
    return {
      searchQuery: this.$route.query.q || ''
    }
  },
  computed: {
    ...mapGetters(['isAuthenticated', 'isAdmin', 'currentUser', 'cartCount'])
  },
  watch: {
    '$route.query.q'(val) {
      this.searchQuery = val || ''
    }
  },
  methods: {
    submitSearch() {
      this.$router
        .push({ name: 'products', query: this.searchQuery ? { q: this.searchQuery } : {} })
        .catch(() => {})
    },
    handleLogout() {
      this.$store.dispatch('logout')
      if (this.$route.meta && (this.$route.meta.requiresAuth || this.$route.meta.requiresAdmin)) {
        this.$router.push('/')
      }
    }
  }
}
</script>

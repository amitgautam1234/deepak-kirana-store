<template>
  <div class="min-vh-100 d-flex align-items-center justify-content-center p-3" style="background: linear-gradient(135deg, #0f291e, #15803d);">
    <div class="bg-white rounded-4 p-4 p-md-5 shadow-lg w-100" style="max-width: 430px;">
      <div class="text-center mb-4">
        <img
          src="/images/owner-deepak.jpg"
          alt="Deepak Kumar"
          class="rounded-circle border border-3 border-warning mb-3"
          style="width: 78px; height: 78px; object-fit: cover;"
        />
        <h2 class="h4 fw-bold text-success mb-1">Admin Dashboard Login</h2>
        <p class="text-muted small mb-0">Deepak Kirana Store Management Portal</p>
      </div>

      <div v-if="errorMsg" class="alert alert-danger small py-2">{{ errorMsg }}</div>

      <form @submit.prevent="submit">
        <div class="mb-3">
          <label class="form-label small fw-semibold">Admin Email</label>
          <input v-model.trim="email" type="email" class="form-control" required />
        </div>
        <div class="mb-3">
          <label class="form-label small fw-semibold">Password</label>
          <input v-model="password" type="password" class="form-control" required />
        </div>
        <button type="submit" class="btn btn-dks-primary w-100 py-2 fw-bold" :disabled="busy">
          <span v-if="busy" class="spinner-border spinner-border-sm me-2"></span>
          Sign In to Admin Panel
        </button>
      </form>

      <div class="text-center mt-4">
        <router-link to="/" class="small text-muted text-decoration-none">
          <i class="bi bi-arrow-left me-1"></i>Back to Customer Storefront
        </router-link>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'AdminLoginView',
  data() {
    return {
      email: '',
      password: '',
      busy: false,
      errorMsg: ''
    }
  },
  methods: {
    async submit() {
      this.errorMsg = ''
      this.busy = true
      try {
        await this.$store.dispatch('adminLogin', { email: this.email, password: this.password })
        this.$router.push(this.$route.query.redirect || '/admin/dashboard')
      } catch (err) {
        this.errorMsg = err.message
      } finally {
        this.busy = false
      }
    }
  }
}
</script>

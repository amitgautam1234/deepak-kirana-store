<template>
  <div id="app" class="d-flex flex-column min-vh-100">
    <StoreNavbar v-if="!hideChrome" />

    <main class="flex-grow-1">
      <router-view />
    </main>

    <StoreFooter v-if="!hideChrome" />

    <!-- Global Toast Notifications -->
    <div class="dks-toast-stack">
      <div
        v-for="t in toasts"
        :key="t.id"
        class="alert shadow-sm d-flex align-items-center justify-content-between py-2 px-3 mb-2 border-0"
        :class="toastClass(t.type)"
        role="alert"
      >
        <span class="small fw-medium">{{ t.message }}</span>
        <button
          type="button"
          class="btn-close btn-close-sm ms-3"
          @click="$store.commit('REMOVE_TOAST', t.id)"
        ></button>
      </div>
    </div>
  </div>
</template>

<script>
import { mapState } from 'vuex'
import StoreNavbar from '@/components/StoreNavbar.vue'
import StoreFooter from '@/components/StoreFooter.vue'

export default {
  name: 'App',
  components: { StoreNavbar, StoreFooter },
  computed: {
    ...mapState(['toasts']),
    hideChrome() {
      return this.$route.matched.some((r) => r.meta && r.meta.hideStoreChrome)
    }
  },
  created() {
    this.$store.dispatch('fetchMe')
    this.$store.dispatch('fetchCategories')
    this.$store.dispatch('fetchCart')
  },
  methods: {
    toastClass(type) {
      const map = {
        success: 'alert-success',
        danger: 'alert-danger',
        warning: 'alert-warning',
        info: 'alert-info'
      }
      return map[type] || 'alert-success'
    }
  }
}
</script>

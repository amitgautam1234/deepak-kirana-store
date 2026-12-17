import Vue from 'vue'
import VueRouter from 'vue-router'
import store from '@/store'

import HomeView from '@/views/HomeView.vue'
import ProductsView from '@/views/ProductsView.vue'
import ProductDetailView from '@/views/ProductDetailView.vue'
import CartView from '@/views/CartView.vue'
import CheckoutView from '@/views/CheckoutView.vue'
import OrdersView from '@/views/OrdersView.vue'
import OrderDetailView from '@/views/OrderDetailView.vue'
import AuthView from '@/views/AuthView.vue'
import ContactView from '@/views/ContactView.vue'
import ProfileView from '@/views/ProfileView.vue'

import AdminLoginView from '@/views/admin/AdminLoginView.vue'
import AdminLayout from '@/views/admin/AdminLayout.vue'
import AdminDashboardView from '@/views/admin/AdminDashboardView.vue'
import AdminProductsView from '@/views/admin/AdminProductsView.vue'
import AdminCategoriesView from '@/views/admin/AdminCategoriesView.vue'
import AdminOrdersView from '@/views/admin/AdminOrdersView.vue'
import AdminCustomersView from '@/views/admin/AdminCustomersView.vue'
import AdminReportsView from '@/views/admin/AdminReportsView.vue'

Vue.use(VueRouter)

const routes = [
  { path: '/', name: 'home', component: HomeView },
  { path: '/products', name: 'products', component: ProductsView },
  { path: '/products/:slug', name: 'product-detail', component: ProductDetailView },
  { path: '/cart', name: 'cart', component: CartView },
  { path: '/checkout', name: 'checkout', component: CheckoutView },
  { path: '/orders', name: 'orders', component: OrdersView, meta: { requiresAuth: true } },
  { path: '/orders/:orderRef', name: 'order-detail', component: OrderDetailView },
  { path: '/profile', name: 'profile', component: ProfileView, meta: { requiresAuth: true } },
  { path: '/login', name: 'login', component: AuthView, props: { initialMode: 'login' } },
  { path: '/register', name: 'register', component: AuthView, props: { initialMode: 'register' } },
  { path: '/reset-password', name: 'reset-password', component: AuthView, props: { initialMode: 'reset' } },
  { path: '/contact', name: 'contact', component: ContactView },

  // Admin Portal
  { path: '/admin/login', name: 'admin-login', component: AdminLoginView, meta: { hideStoreChrome: true } },
  {
    path: '/admin',
    component: AdminLayout,
    meta: { requiresAdmin: true, hideStoreChrome: true },
    children: [
      { path: '', redirect: 'dashboard' },
      { path: 'dashboard', name: 'admin-dashboard', component: AdminDashboardView },
      { path: 'products', name: 'admin-products', component: AdminProductsView },
      { path: 'categories', name: 'admin-categories', component: AdminCategoriesView },
      { path: 'orders', name: 'admin-orders', component: AdminOrdersView },
      { path: 'customers', name: 'admin-customers', component: AdminCustomersView },
      { path: 'reports', name: 'admin-reports', component: AdminReportsView }
    ]
  },
  { path: '*', redirect: '/' }
]

const router = new VueRouter({
  mode: 'history',
  routes,
  scrollBehavior() {
    return { x: 0, y: 0 }
  }
})

router.beforeEach((to, from, next) => {
  const requiresAdmin = to.matched.some((r) => r.meta.requiresAdmin)
  const requiresAuth = to.matched.some((r) => r.meta.requiresAuth)

  if (requiresAdmin) {
    if (!store.getters.isAdmin) {
      return next({ name: 'admin-login', query: { redirect: to.fullPath } })
    }
    return next()
  }

  if (requiresAuth && !store.getters.isAuthenticated) {
    return next({ name: 'login', query: { redirect: to.fullPath } })
  }

  next()
})

export default router

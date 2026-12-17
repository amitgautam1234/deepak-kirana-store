import Vue from 'vue'
import Vuex from 'vuex'
import api from '@/services/api'

Vue.use(Vuex)

let toastSeq = 1

export default new Vuex.Store({
  state: {
    token: localStorage.getItem('dks_token') || null,
    user: JSON.parse(localStorage.getItem('dks_user') || 'null'),
    categories: [],
    cart: {
      items: [],
      summary: {
        item_count: 0,
        subtotal: 0,
        mrp_total: 0,
        product_savings: 0,
        coupon_code: null,
        coupon_discount: 0,
        delivery_charge: 0,
        total_amount: 0,
        total_savings: 0,
        min_order_amount: 99,
        free_delivery_threshold: 499,
        meets_minimum_order: false,
        amount_for_free_delivery: 499,
        stock_issues: []
      }
    },
    cartLoading: false,
    toasts: []
  },

  getters: {
    isAuthenticated: (state) => Boolean(state.token && state.user),
    isAdmin: (state) => Boolean(state.token && state.user && state.user.role === 'admin'),
    currentUser: (state) => state.user,
    cartCount: (state) => state.cart?.summary?.item_count || 0,
    cartItemByProductId: (state) => (productId) =>
      (state.cart?.items || []).find((i) => i.product_id === productId) || null
  },

  mutations: {
    SET_AUTH(state, { token, user }) {
      state.token = token
      state.user = user
      if (token) {
        localStorage.setItem('dks_token', token)
        localStorage.setItem('dks_user', JSON.stringify(user))
      } else {
        localStorage.removeItem('dks_token')
        localStorage.removeItem('dks_user')
      }
    },
    SET_CATEGORIES(state, categories) {
      state.categories = categories
    },
    SET_CART(state, cartData) {
      if (cartData) {
        state.cart = cartData
        if (cartData.session_id) {
          localStorage.setItem('dks_cart_session', cartData.session_id)
        }
      }
    },
    SET_CART_LOADING(state, val) {
      state.cartLoading = val
    },
    PUSH_TOAST(state, toast) {
      state.toasts.push(toast)
    },
    REMOVE_TOAST(state, id) {
      state.toasts = state.toasts.filter((t) => t.id !== id)
    }
  },

  actions: {
    notify({ commit }, { message, type = 'success', duration = 3500 }) {
      const id = toastSeq++
      commit('PUSH_TOAST', { id, message, type })
      setTimeout(() => commit('REMOVE_TOAST', id), duration)
    },

    async fetchMe({ commit, state }) {
      if (!state.token) return
      try {
        const res = await api.get('/auth/me')
        commit('SET_AUTH', { token: state.token, user: res.data.data.user })
      } catch (e) {
        commit('SET_AUTH', { token: null, user: null })
      }
    },

    async login({ commit, dispatch }, credentials) {
      const res = await api.post('/auth/login', credentials)
      const { access_token, user } = res.data.data
      commit('SET_AUTH', { token: access_token, user })
      await dispatch('fetchCart')
      dispatch('notify', { message: `Welcome back, ${user.name}!` })
      return user
    },

    async adminLogin({ commit, dispatch }, credentials) {
      const res = await api.post('/auth/admin/login', credentials)
      const { access_token, user } = res.data.data
      commit('SET_AUTH', { token: access_token, user })
      dispatch('notify', { message: `Welcome to Admin Dashboard, ${user.name}!` })
      return user
    },

    async register({ commit, dispatch }, payload) {
      const res = await api.post('/auth/register', payload)
      const { access_token, user } = res.data.data
      commit('SET_AUTH', { token: access_token, user })
      await dispatch('fetchCart')
      dispatch('notify', { message: `Account created! Welcome to Deepak Kirana Store.` })
      return user
    },

    logout({ commit, dispatch }) {
      commit('SET_AUTH', { token: null, user: null })
      dispatch('fetchCart')
      dispatch('notify', { message: 'You have been logged out.', type: 'info' })
    },

    async fetchCategories({ commit }) {
      const res = await api.get('/categories')
      commit('SET_CATEGORIES', res.data.data || [])
    },

    async fetchCart({ commit }) {
      try {
        const res = await api.get('/cart')
        commit('SET_CART', res.data.data)
      } catch (e) {
        // ignore silent cart fetch error
      }
    },

    async addToCart({ commit, dispatch }, { productId, quantity = 1 }) {
      commit('SET_CART_LOADING', true)
      try {
        const res = await api.post('/cart/items', { product_id: productId, quantity })
        commit('SET_CART', res.data.data)
        dispatch('notify', { message: res.data.message || 'Added to cart!' })
      } catch (err) {
        dispatch('notify', { message: err.message, type: 'danger' })
        throw err
      } finally {
        commit('SET_CART_LOADING', false)
      }
    },

    async updateCartItem({ commit, dispatch }, { itemId, quantity }) {
      commit('SET_CART_LOADING', true)
      try {
        const res = await api.patch(`/cart/items/${itemId}`, { quantity })
        commit('SET_CART', res.data.data)
      } catch (err) {
        dispatch('notify', { message: err.message, type: 'danger' })
        throw err
      } finally {
        commit('SET_CART_LOADING', false)
      }
    },

    async removeCartItem({ commit, dispatch }, itemId) {
      commit('SET_CART_LOADING', true)
      try {
        const res = await api.delete(`/cart/items/${itemId}`)
        commit('SET_CART', res.data.data)
        dispatch('notify', { message: 'Item removed from cart.', type: 'info' })
      } finally {
        commit('SET_CART_LOADING', false)
      }
    },

    async applyCoupon({ commit, dispatch }, code) {
      const res = await api.post('/cart/coupon', { code })
      commit('SET_CART', res.data.data)
      dispatch('notify', { message: res.data.message })
    },

    async removeCoupon({ commit, dispatch }) {
      const res = await api.delete('/cart/coupon')
      commit('SET_CART', res.data.data)
      dispatch('notify', { message: 'Coupon removed.', type: 'info' })
    }
  }
})

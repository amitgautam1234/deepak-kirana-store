<template>
  <div class="container py-5">
    <div class="bg-white border rounded-4 p-4 p-md-5 shadow-sm mx-auto" style="max-width: 460px;">
      <div class="text-center mb-4">
        <span class="dks-logo-badge mb-2">DK</span>
        <h2 class="h4 fw-bold mb-1">{{ title }}</h2>
        <p class="text-muted small mb-0">Deepak Kirana Store Customer Account</p>
      </div>

      <div v-if="errorMsg" class="alert alert-danger small py-2">{{ errorMsg }}</div>
      <div v-if="successMsg" class="alert alert-success small py-2">{{ successMsg }}</div>

      <!-- Login Form -->
      <form v-if="mode === 'login'" @submit.prevent="submitLogin">
        <div class="mb-3">
          <label class="form-label small fw-semibold">Email</label>
          <input v-model.trim="form.email" type="email" class="form-control" required />
        </div>
        <div class="mb-3">
          <label class="form-label small fw-semibold">Password</label>
          <input v-model="form.password" type="password" class="form-control" required />
        </div>
        <button type="submit" class="btn btn-dks-primary w-100 py-2" :disabled="busy">Login</button>
        <div class="d-flex justify-content-between small mt-3">
          <button type="button" class="btn btn-link btn-sm p-0 text-success" @click="mode = 'register'">
            Create an account
          </button>
          <button type="button" class="btn btn-link btn-sm p-0 text-muted" @click="mode = 'forgot'">
            Forgot password?
          </button>
        </div>
      </form>

      <!-- Register Form -->
      <form v-else-if="mode === 'register'" @submit.prevent="submitRegister">
        <div class="mb-3">
          <label class="form-label small fw-semibold">Full Name</label>
          <input v-model.trim="form.name" type="text" class="form-control" required />
        </div>
        <div class="mb-3">
          <label class="form-label small fw-semibold">Email</label>
          <input v-model.trim="form.email" type="email" class="form-control" required />
        </div>
        <div class="mb-3">
          <label class="form-label small fw-semibold">Mobile Number</label>
          <input v-model.trim="form.phone" type="tel" class="form-control" placeholder="10-digit mobile" />
        </div>
        <div class="mb-3">
          <label class="form-label small fw-semibold">Password (min 6 chars)</label>
          <input v-model="form.password" type="password" minlength="6" class="form-control" required />
        </div>
        <button type="submit" class="btn btn-dks-primary w-100 py-2" :disabled="busy">Create Account</button>
        <div class="text-center small mt-3">
          Already registered?
          <button type="button" class="btn btn-link btn-sm p-0 text-success" @click="mode = 'login'">Login</button>
        </div>
      </form>

      <!-- Forgot Password -->
      <form v-else-if="mode === 'forgot'" @submit.prevent="submitForgot">
        <div class="mb-3">
          <label class="form-label small fw-semibold">Registered Email</label>
          <input v-model.trim="form.email" type="email" class="form-control" required />
        </div>
        <button type="submit" class="btn btn-dks-primary w-100 py-2" :disabled="busy">Send Reset Link</button>
        <div class="text-center small mt-3">
          <button type="button" class="btn btn-link btn-sm p-0 text-success" @click="mode = 'login'">Back to Login</button>
        </div>
      </form>

      <!-- Reset Password Confirm -->
      <form v-else @submit.prevent="submitResetConfirm">
        <div class="mb-3">
          <label class="form-label small fw-semibold">Reset Token</label>
          <input v-model.trim="form.token" type="text" class="form-control" required />
        </div>
        <div class="mb-3">
          <label class="form-label small fw-semibold">New Password</label>
          <input v-model="form.new_password" type="password" minlength="6" class="form-control" required />
        </div>
        <button type="submit" class="btn btn-dks-primary w-100 py-2" :disabled="busy">Update Password</button>
      </form>
    </div>
  </div>
</template>

<script>
import api from '@/services/api'

export default {
  name: 'AuthView',
  props: {
    initialMode: { type: String, default: 'login' }
  },
  data() {
    return {
      mode: this.initialMode,
      busy: false,
      errorMsg: '',
      successMsg: '',
      form: {
        name: '',
        email: '',
        phone: '',
        password: '',
        token: this.$route.query.token || '',
        new_password: ''
      }
    }
  },
  computed: {
    title() {
      return {
        login: 'Welcome Back',
        register: 'Create Your Account',
        forgot: 'Reset Your Password',
        reset: 'Set New Password'
      }[this.mode]
    }
  },
  methods: {
    async submitLogin() {
      this.errorMsg = ''
      this.busy = true
      try {
        await this.$store.dispatch('login', { email: this.form.email, password: this.form.password })
        this.$router.push(this.$route.query.redirect || '/')
      } catch (err) {
        this.errorMsg = err.message
      } finally {
        this.busy = false
      }
    },
    async submitRegister() {
      this.errorMsg = ''
      this.busy = true
      try {
        await this.$store.dispatch('register', {
          name: this.form.name,
          email: this.form.email,
          phone: this.form.phone,
          password: this.form.password
        })
        this.$router.push('/')
      } catch (err) {
        this.errorMsg = err.message
      } finally {
        this.busy = false
      }
    },
    async submitForgot() {
      this.errorMsg = ''
      this.successMsg = ''
      this.busy = true
      try {
        const res = await api.post('/auth/password-reset/request', { email: this.form.email })
        this.successMsg = res.data.message
      } catch (err) {
        this.errorMsg = err.message
      } finally {
        this.busy = false
      }
    },
    async submitResetConfirm() {
      this.errorMsg = ''
      this.successMsg = ''
      this.busy = true
      try {
        const res = await api.post('/auth/password-reset/confirm', {
          token: this.form.token,
          new_password: this.form.new_password
        })
        this.successMsg = res.data.message
        this.mode = 'login'
      } catch (err) {
        this.errorMsg = err.message
      } finally {
        this.busy = false
      }
    }
  }
}
</script>

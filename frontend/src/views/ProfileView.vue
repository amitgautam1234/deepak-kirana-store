<template>
  <div class="container py-4">
    <h1 class="h3 fw-bold mb-4"><i class="bi bi-person-circle text-success me-2"></i>My Profile</h1>
    <div class="row g-4">
      <div class="col-md-6">
        <form class="bg-white border rounded-4 p-4 shadow-sm" @submit.prevent="saveProfile">
          <h6 class="fw-bold mb-3">Account Details</h6>
          <div class="mb-3">
            <label class="form-label small fw-semibold">Full Name</label>
            <input v-model.trim="profileForm.name" type="text" class="form-control" required />
          </div>
          <div class="mb-3">
            <label class="form-label small fw-semibold">Email</label>
            <input :value="profileForm.email" type="email" class="form-control" disabled />
          </div>
          <div class="mb-3">
            <label class="form-label small fw-semibold">Mobile Number</label>
            <input v-model.trim="profileForm.phone" type="tel" class="form-control" />
          </div>
          <button type="submit" class="btn btn-dks-primary">Save Changes</button>
        </form>
      </div>
      <div class="col-md-6">
        <div class="bg-white border rounded-4 p-4 shadow-sm">
          <h6 class="fw-bold mb-3">Saved Delivery Addresses</h6>
          <div v-if="!addresses.length" class="text-muted small mb-3">No saved addresses yet.</div>
          <div v-for="a in addresses" :key="a.id" class="border rounded-3 p-3 mb-2 d-flex justify-content-between align-items-start small">
            <div>
              <span class="badge bg-success-subtle text-success mb-1">{{ a.label }}</span>
              <div class="fw-semibold">{{ a.full_name }} ({{ a.phone }})</div>
              <div class="text-muted">{{ a.address_line }} - {{ a.pincode }}</div>
            </div>
            <button class="btn btn-sm btn-outline-danger border-0" @click="deleteAddr(a.id)">
              <i class="bi bi-trash"></i>
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import api from '@/services/api'

export default {
  name: 'ProfileView',
  data() {
    return {
      profileForm: { name: '', email: '', phone: '' },
      addresses: []
    }
  },
  async created() {
    const res = await api.get('/customers/profile')
    const d = res.data.data
    this.profileForm = { name: d.name, email: d.email, phone: d.phone || '' }
    this.addresses = d.addresses || []
  },
  methods: {
    async saveProfile() {
      await api.patch('/customers/profile', {
        name: this.profileForm.name,
        phone: this.profileForm.phone
      })
      await this.$store.dispatch('fetchMe')
      this.$store.dispatch('notify', { message: 'Profile updated successfully!' })
    },
    async deleteAddr(id) {
      await api.delete(`/customers/addresses/${id}`)
      this.addresses = this.addresses.filter((a) => a.id !== id)
      this.$store.dispatch('notify', { message: 'Address removed.', type: 'info' })
    }
  }
}
</script>

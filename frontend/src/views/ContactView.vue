<template>
  <div class="container py-4">
    <div class="row g-4">
      <div class="col-lg-5">
        <div class="bg-white border rounded-4 p-4 shadow-sm h-100">
          <div class="d-flex align-items-center gap-3 mb-4">
            <img
              src="/images/owner-deepak.jpg"
              alt="Deepak Kumar"
              class="rounded-circle border border-2 border-warning"
              style="width: 72px; height: 72px; object-fit: cover;"
            />
            <div>
              <h2 class="h5 fw-bold mb-0 text-success">Deepak Kirana Store</h2>
              <small class="text-muted">Owner: Deepak Kumar</small>
            </div>
          </div>
          <p class="small text-secondary mb-4">
            Have a question about bulk grocery orders, same-day delivery slots, or product availability?
            Send us a message or call directly!
          </p>
          <div class="d-grid gap-3 small">
            <div><i class="bi bi-geo-alt-fill text-success me-2"></i>Main Market Road, Near Hanuman Mandir, Sector 4</div>
            <div><i class="bi bi-telephone-fill text-success me-2"></i>+91 98765 43210</div>
            <div><i class="bi bi-envelope-fill text-success me-2"></i>admin@deepakkirana.store</div>
            <div><i class="bi bi-clock-fill text-success me-2"></i>Open Daily: 7:00 AM – 10:00 PM</div>
          </div>
        </div>
      </div>

      <div class="col-lg-7">
        <form class="bg-white border rounded-4 p-4 shadow-sm" @submit.prevent="submitForm">
          <h4 class="fw-bold mb-3">Send Us a Message</h4>
          <div v-if="sentMsg" class="alert alert-success small">{{ sentMsg }}</div>
          <div v-if="errMsg" class="alert alert-danger small">{{ errMsg }}</div>

          <div class="row g-3">
            <div class="col-md-6">
              <label class="form-label small fw-semibold">Your Name *</label>
              <input v-model.trim="form.name" type="text" class="form-control" required />
            </div>
            <div class="col-md-6">
              <label class="form-label small fw-semibold">Email *</label>
              <input v-model.trim="form.email" type="email" class="form-control" required />
            </div>
            <div class="col-md-6">
              <label class="form-label small fw-semibold">Mobile Number</label>
              <input v-model.trim="form.phone" type="tel" class="form-control" />
            </div>
            <div class="col-md-6">
              <label class="form-label small fw-semibold">Subject *</label>
              <input v-model.trim="form.subject" type="text" class="form-control" required />
            </div>
            <div class="col-12">
              <label class="form-label small fw-semibold">Message *</label>
              <textarea v-model.trim="form.message" rows="4" class="form-control" required></textarea>
            </div>
          </div>
          <button type="submit" class="btn btn-dks-primary mt-3 px-4" :disabled="busy">
            <span v-if="busy" class="spinner-border spinner-border-sm me-2"></span>
            Send Message
          </button>
        </form>
      </div>
    </div>
  </div>
</template>

<script>
import api from '@/services/api'

export default {
  name: 'ContactView',
  data() {
    return {
      busy: false,
      sentMsg: '',
      errMsg: '',
      form: { name: '', email: '', phone: '', subject: '', message: '' }
    }
  },
  methods: {
    async submitForm() {
      this.busy = true
      this.sentMsg = ''
      this.errMsg = ''
      try {
        const res = await api.post('/contact', this.form)
        this.sentMsg = res.data.message
        this.form = { name: '', email: '', phone: '', subject: '', message: '' }
      } catch (err) {
        this.errMsg = err.message
      } finally {
        this.busy = false
      }
    }
  }
}
</script>

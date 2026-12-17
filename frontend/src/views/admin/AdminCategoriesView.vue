<template>
  <div>
    <div class="d-flex justify-content-between align-items-center mb-4">
      <div>
        <h1 class="h4 fw-bold mb-0">Category Management</h1>
        <small class="text-muted">Create, organize, and control category visibility</small>
      </div>
      <button class="btn btn-dks-primary btn-sm px-3" @click="openCreate">
        <i class="bi bi-plus-lg me-1"></i>Add Category
      </button>
    </div>

    <div class="row g-3">
      <div class="col-md-6 col-xl-4" v-for="c in categories" :key="c.id">
        <div class="bg-white border rounded-4 p-3 shadow-sm d-flex align-items-center gap-3">
          <img :src="c.image_url" class="rounded-3 border" style="width: 64px; height: 64px; object-fit: cover;" />
          <div class="flex-grow-1 min-w-0">
            <div class="fw-bold text-truncate">{{ c.name }}</div>
            <div class="small text-muted">{{ c.product_count || 0 }} active products</div>
            <span class="badge mt-1" :class="c.is_active ? 'bg-success-subtle text-success' : 'bg-secondary'">
              {{ c.is_active ? 'Visible' : 'Hidden' }}
            </span>
          </div>
          <div class="d-flex flex-column gap-1">
            <button class="btn btn-sm btn-outline-primary" @click="openEdit(c)">Edit</button>
            <button class="btn btn-sm btn-outline-danger" @click="deleteCat(c)">Delete</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Modal -->
    <div v-if="showModal" class="modal d-block" style="background: rgba(0,0,0,0.45);">
      <div class="modal-dialog">
        <form class="modal-content rounded-4" @submit.prevent="saveCat">
          <div class="modal-header">
            <h5 class="modal-title fw-bold">{{ editingId ? 'Edit Category' : 'Add Category' }}</h5>
            <button type="button" class="btn-close" @click="showModal = false"></button>
          </div>
          <div class="modal-body d-grid gap-3">
            <div>
              <label class="form-label small fw-semibold">Category Name *</label>
              <input v-model.trim="form.name" class="form-control" required />
            </div>
            <div>
              <label class="form-label small fw-semibold">Description</label>
              <textarea v-model.trim="form.description" rows="2" class="form-control"></textarea>
            </div>
            <div>
              <label class="form-label small fw-semibold">Image URL</label>
              <input v-model.trim="form.image_url" class="form-control" />
            </div>
            <div>
              <label class="form-label small fw-semibold">Or Upload Image</label>
              <input type="file" accept="image/*" class="form-control form-control-sm" @change="uploadImage" />
            </div>
            <div class="form-check form-switch">
              <input id="catVis" v-model="form.is_active" class="form-check-input" type="checkbox" />
              <label class="form-check-label small" for="catVis">Visible on Storefront</label>
            </div>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-light" @click="showModal = false">Cancel</button>
            <button type="submit" class="btn btn-dks-primary">Save Category</button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script>
import api from '@/services/api'

export default {
  name: 'AdminCategoriesView',
  data() {
    return { categories: [], showModal: false, editingId: null, form: {} }
  },
  created() {
    this.loadCategories()
  },
  methods: {
    async loadCategories() {
      const res = await api.get('/admin/categories')
      this.categories = res.data.data || []
    },
    openCreate() {
      this.editingId = null
      this.form = { name: '', description: '', image_url: '', is_active: true, display_order: 0 }
      this.showModal = true
    },
    openEdit(c) {
      this.editingId = c.id
      this.form = { ...c }
      this.showModal = true
    },
    async uploadImage(e) {
      const file = e.target.files[0]
      if (!file) return
      const fd = new FormData()
      fd.append('image', file)
      const res = await api.post('/admin/categories/upload-image', fd, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      this.form.image_url = res.data.data.image_url
      this.$store.dispatch('notify', { message: 'Category image uploaded!' })
    },
    async saveCat() {
      try {
        if (this.editingId) {
          await api.put(`/admin/categories/${this.editingId}`, this.form)
        } else {
          await api.post('/admin/categories', this.form)
        }
        this.showModal = false
        this.$store.dispatch('notify', { message: 'Category saved!' })
        this.loadCategories()
        this.$store.dispatch('fetchCategories')
      } catch (err) {
        this.$store.dispatch('notify', { message: err.message, type: 'danger' })
      }
    },
    async deleteCat(c) {
      if (!confirm(`Delete category "${c.name}"?`)) return
      try {
        await api.delete(`/admin/categories/${c.id}`)
        this.$store.dispatch('notify', { message: 'Category deleted.', type: 'info' })
        this.loadCategories()
      } catch (err) {
        this.$store.dispatch('notify', { message: err.message, type: 'danger' })
      }
    }
  }
}
</script>

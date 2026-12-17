<template>
  <div>
    <div class="d-flex flex-wrap justify-content-between align-items-center mb-4 gap-2">
      <div>
        <h1 class="h4 fw-bold mb-0">Product Management</h1>
        <small class="text-muted">Manage store inventory, prices, discounts &amp; images</small>
      </div>
      <button class="btn btn-dks-primary btn-sm px-3" @click="openCreate">
        <i class="bi bi-plus-lg me-1"></i>Add Product
      </button>
    </div>

    <!-- Search & Filter Bar -->
    <div class="bg-white border rounded-4 p-3 mb-3 shadow-sm d-flex flex-wrap gap-2">
      <input v-model.trim="q" type="search" class="form-control form-control-sm" style="max-width: 260px;" placeholder="Search name, SKU, brand..." @keyup.enter="loadProducts(1)" />
      <select v-model="categoryId" class="form-select form-select-sm" style="width: auto;" @change="loadProducts(1)">
        <option value="">All Categories</option>
        <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
      </select>
      <div class="form-check form-switch align-self-center ms-2 small">
        <input id="lowStockFilter" v-model="lowStockOnly" class="form-check-input" type="checkbox" @change="loadProducts(1)" />
        <label class="form-check-label" for="lowStockFilter">Low Stock Only</label>
      </div>
      <button class="btn btn-sm btn-outline-success ms-auto" @click="loadProducts(1)">Search</button>
    </div>

    <!-- Product Table -->
    <div class="bg-white border rounded-4 shadow-sm overflow-hidden">
      <div class="table-responsive">
        <table class="table table-hover align-middle small mb-0">
          <thead class="table-light">
            <tr>
              <th>Product</th>
              <th>Category</th>
              <th>Price (MRP / Sell)</th>
              <th>Stock</th>
              <th>Status</th>
              <th class="text-end">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in products" :key="p.id">
              <td>
                <div class="d-flex align-items-center gap-2">
                  <img :src="p.image_url" class="rounded border" style="width: 44px; height: 44px; object-fit: cover;" />
                  <div>
                    <div class="fw-bold">{{ p.name }}</div>
                    <div class="text-muted" style="font-size: 0.72rem;">{{ p.unit }} &bull; {{ p.sku }}</div>
                  </div>
                </div>
              </td>
              <td>{{ p.category_name }}</td>
              <td>
                <span class="fw-bold text-success">&#8377;{{ p.selling_price }}</span>
                <span v-if="p.original_price > p.selling_price" class="text-muted text-decoration-line-through ms-1">&#8377;{{ p.original_price }}</span>
              </td>
              <td>
                <span class="badge" :class="p.is_low_stock ? 'bg-danger' : 'bg-success-subtle text-success'">
                  {{ p.stock_quantity }}
                </span>
              </td>
              <td>
                <span class="badge" :class="p.is_available ? 'bg-success' : 'bg-secondary'">
                  {{ p.is_available ? 'Available' : 'Hidden' }}
                </span>
              </td>
              <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" @click="openEdit(p)">Edit</button>
                <button class="btn btn-sm btn-outline-danger" @click="deleteProduct(p)">Delete</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Add / Edit Product Modal -->
    <div v-if="showModal" class="modal d-block" style="background: rgba(0,0,0,0.45);">
      <div class="modal-dialog modal-lg modal-dialog-scrollable">
        <form class="modal-content rounded-4" @submit.prevent="saveProduct">
          <div class="modal-header">
            <h5 class="modal-title fw-bold">{{ editingId ? 'Edit Product' : 'Add New Product' }}</h5>
            <button type="button" class="btn-close" @click="showModal = false"></button>
          </div>
          <div class="modal-body">
            <div class="row g-3">
              <div class="col-md-6">
                <label class="form-label small fw-semibold">Product Name *</label>
                <input v-model.trim="form.name" class="form-control" required />
              </div>
              <div class="col-md-6">
                <label class="form-label small fw-semibold">Category *</label>
                <select v-model="form.category_id" class="form-select" required>
                  <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
                </select>
              </div>
              <div class="col-md-4">
                <label class="form-label small fw-semibold">Brand</label>
                <input v-model.trim="form.brand" class="form-control" />
              </div>
              <div class="col-md-4">
                <label class="form-label small fw-semibold">Unit *</label>
                <input v-model.trim="form.unit" class="form-control" placeholder="1 kg / 500 g / 1 L" required />
              </div>
              <div class="col-md-4">
                <label class="form-label small fw-semibold">Stock Quantity *</label>
                <input v-model.number="form.stock_quantity" type="number" min="0" class="form-control" required />
              </div>
              <div class="col-md-6">
                <label class="form-label small fw-semibold">Original Price (MRP ₹) *</label>
                <input v-model.number="form.original_price" type="number" step="0.01" min="1" class="form-control" required />
              </div>
              <div class="col-md-6">
                <label class="form-label small fw-semibold">Selling Price (₹) *</label>
                <input v-model.number="form.selling_price" type="number" step="0.01" min="1" class="form-control" required />
              </div>
              <div class="col-md-8">
                <label class="form-label small fw-semibold">Image URL</label>
                <input v-model.trim="form.image_url" class="form-control" placeholder="https://..." />
              </div>
              <div class="col-md-4">
                <label class="form-label small fw-semibold">Or Upload Image</label>
                <input type="file" accept="image/*" class="form-control form-control-sm" @change="handleUpload" />
              </div>
              <div class="col-12">
                <label class="form-label small fw-semibold">Description</label>
                <textarea v-model.trim="form.description" rows="2" class="form-control"></textarea>
              </div>
              <div class="col-12 d-flex flex-wrap gap-4">
                <div class="form-check">
                  <input id="pAvail" v-model="form.is_available" class="form-check-input" type="checkbox" />
                  <label class="form-check-label small" for="pAvail">Available for Sale</label>
                </div>
                <div class="form-check">
                  <input id="pFeat" v-model="form.is_featured" class="form-check-input" type="checkbox" />
                  <label class="form-check-label small" for="pFeat">Featured</label>
                </div>
                <div class="form-check">
                  <input id="pBest" v-model="form.is_bestseller" class="form-check-input" type="checkbox" />
                  <label class="form-check-label small" for="pBest">Best Seller</label>
                </div>
              </div>
            </div>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-light" @click="showModal = false">Cancel</button>
            <button type="submit" class="btn btn-dks-primary" :disabled="saving">Save Product</button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script>
import api from '@/services/api'

export default {
  name: 'AdminProductsView',
  data() {
    return {
      products: [],
      categories: [],
      q: '',
      categoryId: '',
      lowStockOnly: false,
      showModal: false,
      editingId: null,
      saving: false,
      form: {}
    }
  },
  async created() {
    const catRes = await api.get('/admin/categories')
    this.categories = catRes.data.data || []
    this.loadProducts(1)
  },
  methods: {
    async loadProducts(page = 1) {
      const params = { page, per_page: 50 }
      if (this.q) params.q = this.q
      if (this.categoryId) params.category_id = this.categoryId
      if (this.lowStockOnly) params.low_stock = 1
      const res = await api.get('/admin/products', { params })
      this.products = res.data.data || []
    },
    openCreate() {
      this.editingId = null
      this.form = {
        name: '',
        category_id: this.categories[0]?.id || '',
        brand: '',
        unit: '1 kg',
        original_price: 100,
        selling_price: 90,
        stock_quantity: 20,
        image_url: '',
        description: '',
        is_available: true,
        is_featured: false,
        is_bestseller: false,
        is_demo: false
      }
      this.showModal = true
    },
    openEdit(p) {
      this.editingId = p.id
      this.form = { ...p }
      this.showModal = true
    },
    async handleUpload(e) {
      const file = e.target.files[0]
      if (!file) return
      const fd = new FormData()
      fd.append('image', file)
      const res = await api.post('/admin/products/upload-image', fd, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      this.form.image_url = res.data.data.image_url
      this.$store.dispatch('notify', { message: 'Image uploaded!' })
    },
    async saveProduct() {
      this.saving = true
      try {
        if (this.editingId) {
          await api.put(`/admin/products/${this.editingId}`, this.form)
        } else {
          await api.post('/admin/products', this.form)
        }
        this.showModal = false
        this.$store.dispatch('notify', { message: 'Product saved successfully!' })
        this.loadProducts(1)
      } catch (err) {
        this.$store.dispatch('notify', { message: err.message, type: 'danger' })
      } finally {
        this.saving = false
      }
    },
    async deleteProduct(p) {
      if (!confirm(`Delete "${p.name}"?`)) return
      await api.delete(`/admin/products/${p.id}`)
      this.$store.dispatch('notify', { message: 'Product deleted.', type: 'info' })
      this.loadProducts(1)
    }
  }
}
</script>

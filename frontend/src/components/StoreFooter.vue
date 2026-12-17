<template>
  <footer class="bg-dark text-light mt-5 pt-5 pb-4">
    <div class="container">
      <div class="row g-4">
        <div class="col-lg-4">
          <div class="d-flex align-items-center gap-2 mb-3">
            <span class="dks-logo-badge">DK</span>
            <div>
              <h5 class="mb-0 fw-bold text-white">Deepak Kirana Store</h5>
              <small class="text-warning">Your Trusted Neighborhood Grocery Store</small>
            </div>
          </div>
          <p class="text-secondary small mb-3">
            Bringing fresh fruits, vegetables, staples, dairy, spices, and household essentials
            straight from our neighborhood kirana store to your kitchen with reliable doorstep delivery.
          </p>
          <div class="small text-secondary">
            <div><i class="bi bi-geo-alt-fill text-warning me-2"></i>Main Market Road, Near Hanuman Mandir, Sector 4</div>
            <div class="mt-1"><i class="bi bi-telephone-fill text-warning me-2"></i>+91 98765 43210 (7 AM – 10 PM)</div>
            <div class="mt-1"><i class="bi bi-envelope-fill text-warning me-2"></i>admin@deepakkirana.store</div>
          </div>
        </div>

        <div class="col-6 col-lg-3">
          <h6 class="text-warning fw-bold mb-3">Quick Links</h6>
          <ul class="list-unstyled small d-grid gap-2">
            <li><router-link to="/" class="text-secondary text-decoration-none">Home</router-link></li>
            <li><router-link to="/products" class="text-secondary text-decoration-none">All Products</router-link></li>
            <li><router-link to="/cart" class="text-secondary text-decoration-none">Shopping Cart</router-link></li>
            <li><router-link to="/orders" class="text-secondary text-decoration-none">My Orders</router-link></li>
            <li><router-link to="/contact" class="text-secondary text-decoration-none">Contact Us</router-link></li>
          </ul>
        </div>

        <div class="col-6 col-lg-3">
          <h6 class="text-warning fw-bold mb-3">Popular Categories</h6>
          <ul class="list-unstyled small d-grid gap-2">
            <li><router-link to="/products?category=fruits" class="text-secondary text-decoration-none">Fresh Fruits</router-link></li>
            <li><router-link to="/products?category=vegetables" class="text-secondary text-decoration-none">Vegetables</router-link></li>
            <li><router-link to="/products?category=dairy-and-bakery" class="text-secondary text-decoration-none">Dairy &amp; Bakery</router-link></li>
            <li><router-link to="/products?category=atta-rice-and-dal" class="text-secondary text-decoration-none">Atta, Rice &amp; Dal</router-link></li>
            <li><router-link to="/products?category=spices-and-masala" class="text-secondary text-decoration-none">Spices &amp; Masala</router-link></li>
          </ul>
        </div>

        <div class="col-lg-2">
          <h6 class="text-warning fw-bold mb-3">Store Owner</h6>
          <ul class="list-unstyled small d-grid gap-2">
            <li>
              <router-link to="/admin/login" class="btn btn-sm btn-outline-warning w-100">
                <i class="bi bi-shield-lock me-1"></i>Admin Portal
              </router-link>
            </li>
          </ul>
          <p class="text-secondary mt-3 mb-0" style="font-size: 0.72rem;">
            * Sample catalog prices shown are for demonstration and can be updated anytime from Admin.
          </p>
        </div>
      </div>

      <hr class="border-secondary my-4" />
      <div class="d-flex flex-column flex-sm-row justify-content-between align-items-center small text-secondary gap-2">
        <span>&copy; {{ new Date().getFullYear() }} Deepak Kirana Store. All rights reserved.</span>
        <span>Cash on Delivery Available &bull; Free Delivery on orders above &#8377;499</span>
      </div>
    </div>
  </footer>
</template>

<script>
export default {
  name: 'StoreFooter'
}
</script>

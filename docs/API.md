# Deepak Kirana Store — REST API Reference

Base URL: `/api`
All responses follow a consistent JSON envelope:
- Success: `{"success": true, "data": ..., "message": "...", "meta": {...}}`
- Error: `{"success": false, "error": "...", "code": "...", "errors": {...}}`

## Health
- `GET /api/health` — Database and Redis readiness check.

## Authentication (`/api/auth`)
- `POST /api/auth/register` — Register customer account (queues welcome email).
- `POST /api/auth/login` — Customer login (merges guest `X-Cart-Session` cart).
- `POST /api/auth/admin/login` — Separate admin authentication endpoint.
- `GET /api/auth/me` — Current authenticated user profile.
- `POST /api/auth/password-reset/request` — Request password reset token email.
- `POST /api/auth/password-reset/confirm` — Confirm password reset with token.
- `POST /api/auth/change-password` — Change password for authenticated user.

## Catalog (`/api/categories`, `/api/products`)
- `GET /api/categories` — List active grocery categories with product counts.
- `GET /api/categories/<slug_or_id>` — Category details.
- `GET /api/products` — Search (`q`), filter (`category`, `featured`, `bestseller`, `on_offer`, `in_stock`), sort (`popular`, `price_asc`, `price_desc`, `discount`, `newest`), paginate (`page`, `per_page`).
- `GET /api/products/<slug_or_id>` — Product detail + related products.

## Cart & Coupons (`/api/cart`, `/api/coupons`)
- `GET /api/cart` — Fetch cart & backend-calculated totals (supports JWT or `X-Cart-Session`).
- `POST /api/cart/items` — Add product with stock validation.
- `PATCH /api/cart/items/<item_id>` — Update item quantity (`<= 0` removes).
- `DELETE /api/cart/items/<item_id>` — Remove item.
- `DELETE /api/cart` — Clear cart.
- `POST /api/cart/coupon` — Apply discount coupon.
- `DELETE /api/cart/coupon` — Remove coupon.
- `GET /api/coupons/active` — List active promotional coupons.

## Checkout & Orders (`/api/checkout`, `/api/orders`)
- `POST /api/checkout` — Transaction-safe order creation with stock locking, `X-Idempotency-Key` protection, and transactional `EmailOutbox`.
- `GET /api/orders` — Customer order history (paginated).
- `GET /api/orders/<order_ref>` — Order detail (by ID or `order_number`).
- `POST /api/orders/<order_id>/cancel` — Customer cancellation (restores inventory).

## Customers & Contact (`/api/customers`, `/api/contact`)
- `GET/PATCH /api/customers/profile` — View/update profile.
- `GET/POST/DELETE /api/customers/addresses` — Manage saved delivery addresses.
- `POST /api/contact` — Submit contact message (notifies store admin asynchronously).

## Admin Dashboard (`/api/admin` — requires Admin JWT)
- `GET /api/admin/dashboard` — KPIs, 7-day sales chart, low-stock alerts, recent orders.
- `GET/POST/PUT/DELETE /api/admin/products` + `POST /api/admin/products/upload-image`
- `GET/POST/PUT/DELETE /api/admin/categories` + `POST /api/admin/categories/upload-image`
- `GET /api/admin/orders`, `PATCH /api/admin/orders/<id>/status`, `POST /api/admin/orders/<id>/cancel`
- `GET /api/admin/customers`, `GET /api/admin/customers/<id>`, `PATCH /api/admin/customers/<id>/status`
- `GET/POST/DELETE /api/admin/coupons`
- `GET /api/admin/reports?period=daily|weekly|monthly`
- `GET /api/admin/reports/export/csv?period=daily|weekly|monthly`
- `GET /api/admin/messages`, `GET /api/admin/notifications`

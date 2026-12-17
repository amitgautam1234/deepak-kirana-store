# Deepak Kirana Store — Online Grocery Delivery Platform

A complete, production-ready online grocery shopping platform for **Deepak Kirana Store**, built with **Vue.js 2 + Bootstrap 5** on the frontend, **Flask + SQLAlchemy + PostgreSQL** on the backend, and **Redis + Celery 5 + Celery Beat** for asynchronous email delivery, low-stock monitoring, and scheduled sales reports.

---

## Features

### Customer Storefront
- Modern grocery UI inspired by Blinkit & Zepto in Deepak Kirana Store's fresh green & yellow brand palette.
- Homepage featuring promotional hero banner, 12 grocery categories, best-sellers, featured items, active coupons, delivery info, and a dedicated **Meet the Owner (Deepak Kumar)** section.
- 54 clearly marked demonstration grocery products across 12 categories (easily editable or replaceable in Admin).
- Real-time search, category filtering, price/discount sorting, pagination, and out-of-stock indicators.
- Persistent shopping cart (works for both guest sessions and logged-in customers with automatic cart merge on login).
- Backend-authoritative pricing, coupon validation (`WELCOME10`, `FRESH50`, `KIRANA100`), minimum order checks, and free delivery progress.
- Transaction-safe checkout with `X-Idempotency-Key` duplicate-order prevention, stock deduction, historical price preservation, and Cash on Delivery (extensible `Payment` model for future online gateways).
- Customer order history, live 5-step order status tracker, and order cancellation with automatic inventory restoration.

### Admin Dashboard (`/admin/login`)
- Separate, role-protected Admin authentication system.
- Overview KPIs (Total & Today's Orders/Revenue, Pending Orders, Customers, Low-Stock Alerts) + 7-day Sales Revenue chart.
- Full Product & Category CRUD with Cloudinary image upload (plus local fallback in dev).
- Order Management with search, status/date filters, status workflow (`Pending → Confirmed → Preparing → Out for Delivery → Delivered`), and cancellation with stock restoration.
- Customer Management with order history and account activation controls.
- Daily, Weekly, and Monthly Sales Reports with Best-Selling Products and one-click **CSV Export**.

### Redis, Celery & Transactional Email Outbox
- Critical order/account emails are persisted inside `email_outbox` in the same database transaction as the order so notifications are never silently lost even if Redis is briefly unavailable.
- 10 responsive HTML + plain-text email templates (Welcome, Order Confirmation, Accepted, Dispatched, Delivered, Cancelled, Password Reset, Contact Form, Low-Stock Alert, Daily Sales Summary).
- Retry policies with exponential backoff, task time limits, and Celery Beat scheduled jobs (Outbox relay, Low-stock checks, Daily 9 PM IST sales summary, Pending order reminders, Expired token & stale cart cleanup).

---

## Folder Structure

```text
deepak-kirana-store/
├── backend/
│   ├── app/
│   │   ├── models/          # 17 normalized SQLAlchemy models
│   │   ├── routes/          # Modular REST API blueprints
│   │   ├── services/        # Pricing, transaction-safe orders, email, Cloudinary storage
│   │   ├── tasks/           # Celery worker & Celery Beat tasks
│   │   ├── templates/emails/# 10 responsive HTML + plain-text email templates
│   │   └── utils/           # Auth decorators & validators
│   ├── migrations/          # Alembic / Flask-Migrate migrations
│   ├── tests/               # Automated pytest suite
│   ├── celery_app.py
│   ├── run.py
│   ├── seed.py              # Idempotent seed script (12 categories, 54 demo products)
│   └── requirements.txt
├── frontend/
│   ├── public/images/       # Owner photo & static assets
│   ├── src/
│   │   ├── assets/          # Custom CSS design system
│   │   ├── components/      # Navbar, Footer, ProductCard
│   │   ├── views/           # Customer storefront + admin/ dashboard views
│   │   ├── router/          # Vue Router 3 with role-based guards
│   │   ├── store/           # Vuex 3 state management
│   │   └── services/        # Axios API client
│   ├── vite.config.js
│   └── package.json
├── deployment/build.sh
├── docs/API.md
├── .env.example
└── render.yaml
```

---

## Local Installation & Setup

### 1. Environment Configuration
Copy `.env.example` to `backend/.env` and fill in your local PostgreSQL, Redis, SMTP, and Cloudinary credentials:
```bash
cp .env.example backend/.env
```

### 2. Backend Setup (Python 3.12)
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
export FLASK_APP=run.py   # PowerShell: $env:FLASK_APP="run.py"
flask db upgrade
python seed.py
python run.py
```
Backend runs at `http://127.0.0.1:5000`.

### 3. Redis, Celery Worker & Celery Beat
Start Redis locally (e.g., `redis-server`), then in two terminals inside `backend/`:
```bash
# Terminal 1: Celery Worker
celery -A celery_app.celery_app worker --loglevel=info

# Terminal 2: Celery Beat Scheduler
celery -A celery_app.celery_app beat --loglevel=info
```

### 4. Frontend Setup (Vue.js 2)
```bash
cd frontend
npm install
npm run dev
```
Storefront runs at `http://localhost:8080`. For production build:
```bash
npm run build
```
Once built into `frontend/dist`, Flask automatically serves the Vue production bundle at `http://127.0.0.1:5000`.

---

## Running Automated Tests

```bash
cd backend
pytest -v
```
Tests run against an isolated in-memory test database with mocked email delivery and cover registration, login, admin RBAC, password reset, cart & coupon calculations, stock validation, idempotent checkout, historical price preservation, order cancellation & stock restoration, admin CRUD, CSV reports, and Celery retry handling.

---

## Default Seeded Accounts (Local Development)

> **Important:** Change `ADMIN_EMAIL` and `ADMIN_PASSWORD` via environment variables before deploying to production.

- **Admin Portal (`/admin/login`):** `admin@deepakkirana.store` / `DeepakAdmin@123`
- **Demo Customer (`/login`):** `customer@deepakkirana.store` / `Customer@123`

---

## Deploying to Render

1. Push this repository to GitHub.
2. In the [Render Dashboard](https://dashboard.render.com/), click **New → Blueprint** and select your repository.
3. Render automatically reads `render.yaml` and provisions:
   - **PostgreSQL** (`deepak-kirana-db`)
   - **Redis / Key Value** (`deepak-kirana-redis`)
   - **Web Service** (`deepak-kirana-web` running Gunicorn + serving Vue 2 production build, health-checked at `/api/health`)
   - **Celery Worker** (`deepak-kirana-celery-worker`)
   - **Celery Beat** (`deepak-kirana-celery-beat`)
4. Configure the secret environment variables prompted by Render (`MAIL_USERNAME`, `MAIL_PASSWORD`, `STORE_ADMIN_EMAIL`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, and `CLOUDINARY_*` for persistent product/category image storage).
5. Once deployed, verify `https://<your-render-url>/api/health` returns `{"success": true, "data": {"status": "healthy", ...}}`.

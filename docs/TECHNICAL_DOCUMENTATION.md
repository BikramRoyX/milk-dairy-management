# Milkroute Technical Documentation

**Official academic project title:** Milk Dairy Management and Home Delivery System
**Application brand:** Milkroute
**Project context:** IGNOU BCA BCSP-064

## Architecture

- **Frontend:** React 18, Vite, React Router, Axios, React Hook Form, Chart.js, and Lucide React. Hosted as a static Vite app on Vercel.
- **API:** Flask application factory in backend/app.py, SQLAlchemy models in backend/models.py, routes under backend/routes, JWT authorization, bcrypt password hashing. Hosted on Render.
- **Database:** MySQL 8 through PyMySQL for staging/production and CI; SQLite is reserved for fast unit tests. A MySQL-protocol-compatible TiDB deployment is also supported, but is not Oracle MySQL 8.
- **Source and CI:** GitHub and GitHub Actions.
- **AI coding assistance:** Codex.
- **External service dependencies:** Redis is required only when Celery recurring jobs are enabled. SMTP is required for outbound email. No payment gateway is connected.

## Startup and configuration

The app configures the selected frontend origin for CORS, initializes SQLAlchemy, Flask-Migrate and JWT, registers API blueprints, and exposes liveness/readiness endpoints. Staging and production require a MySQL SQLAlchemy URL, TLS, a specific HTTPS frontend origin, and independent non-placeholder JWT_SECRET_KEY and QR_SECRET values of at least 32 characters.

MySQL URLs are normalized to the PyMySQL driver. Staging and production database connections use certificate-verified TLS; DB_SSL_CA may point to the provider CA certificate. SQLAlchemy pool settings are controlled by DB_POOL_SIZE, DB_MAX_OVERFLOW, DB_POOL_TIMEOUT, and DB_POOL_RECYCLE.

GET /api/health/live is a liveness check. GET /api/health/ready executes SELECT 1 and returns 503 if the database cannot be reached. Neither endpoint has been verified on a deployed Render service.

## Authentication and roles

Roles are ADMIN, CUSTOMER, and DELIVERY. The API enforces roles and customer record ownership on the server. JWTs expire after eight hours and are checked against revocation and auth-version state. The browser stores access tokens in sessionStorage. This has not received a browser security test; see SECURITY_REVIEW.md.

The public login page has no shared demo credentials. Customers register their own accounts. Approved administrators can self-register with the private `ADMIN_REGISTRATION_KEY` when configured; the signup stores a business name and service area. Delivery accounts are created by an administrator.

## Business workflows

Orders and subscriptions use server-side calculations and ownership checks. Schedule generation is available through the admin API and is idempotent on the subscription/date unique constraint. Monthly billing is an admin API operation; a unique customer/month/year key prevents duplicate bills. Inventory and delivery confirmation record stock movement transactions. QR payloads bind delivery, subscription, schedule date and expiry; completion verifies the assigned executive and terminal status. Manual payment records update balances; no payment gateway is connected.

Business dates use Asia/Kolkata. One-shot schedule/billing commands remain in backend/tasks.py. Optional Celery tasks in backend/background_tasks.py run daily delivery generation at 22:00 and prior-month billing on day one at 01:15 Asia/Kolkata. They are not active unless CELERY_ENABLED, REDIS_URL, and a single worker/beat process are configured. Readiness checks Redis when enabled. SMTP emails remain disabled until their provider settings are configured.

## API inventory

Detailed routes, roles, validation, and request shapes are documented in backend/API.md. Route families include authentication/staff, customers, products, orders, subscriptions, deliveries, billing, inventory, suppliers, complaints, notifications, analytics/reports, and health.

## Migrations and database safety

Flask-Migrate and Alembic are enabled. Revision `20261118_0001` is the fresh MySQL baseline; it refuses to proceed when application tables already exist. Its downgrade intentionally refuses to drop tables/data. It does not convert or import PostgreSQL data. Migrate existing records only through a separately planned and rehearsed export/import. Validate revisions and schema only against disposable local MySQL 8 databases or GitHub Actions' ephemeral service.

The migration baseline currently creates tables from the checked-in model metadata. Revision `20261127_0004` adds the nullable `users.business_name` field used by administrator registration and the overview page. After the baseline has been applied, future model changes must add a reviewed Alembic revision and validate it before deployment.

## Deployment

Vercel uses frontend/ as its project root and VITE_API_URL as the public API base URL. Render uses render.yaml for production. TiDB/MySQL connection details and certificate must be configured privately. Provider URLs and deployment status are not known from this checkout. See DEPLOYMENT.md.

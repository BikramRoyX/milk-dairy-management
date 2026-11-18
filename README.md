# Milk Dairy Management and Home Delivery System

Application brand: **Milkroute**.

Flask and React implementation of the IGNOU BCSP-064 report scope: customer subscriptions, area-assigned delivery schedule, expiring signed QR confirmation, monthly bills and payment records, transactional inventory, complaints, analytics, CSV/XLSX/PDF reports, suppliers and purchase receipts.

## Stack and structure

Python/Flask, SQLAlchemy, PostgreSQL (Psycopg 3), Alembic/Flask-Migrate, JWT, bcrypt, React 18, Vite, Tailwind CSS, React Router, Axios, React Hook Form, Recharts, Lucide React, and pytest. Backend code is under `backend/` (`routes/`, `services/`, `tests/`, `migrations/`). The role-based React/Vite frontend is under `frontend/`.

## Setup

Requirements: Python 3.11, Node.js 24, and PostgreSQL 16+. Create a local disposable database named `milkroute_dev`, set `DATABASE_URL` in an ignored local `.env`, and apply the versioned schema with `cd backend && flask --app app db upgrade`. The initial revision refuses to run over a database that already contains application tables. Copy `backend/.env.development.example` to `backend/.env`, set `APP_ENV=development`, and provide distinct random values of at least 32 characters for `JWT_SECRET_KEY` and `QR_SECRET`. The application refuses to start when secrets are missing, reused, too short, or known placeholders. `.env` is ignored by git. Create and activate a Python virtual environment, then run `pip install -r backend/requirements.txt`. Demo data is optional and fictional: set `DEMO_DATABASE_URL` equal to `DATABASE_URL` and `ALLOW_DEMO_SEED=true` only for an isolated database, then run `python backend/seed.py`. The seed command refuses production, requires staging/demo target checks, and never creates tables. Start the API with `cd backend && flask --app app run`. Admins can generate delivery schedules in the dashboard; one-shot maintenance commands are `python tasks.py schedule [--date YYYY-MM-DD]` and `python tasks.py billing --month MM --year YYYY`. No worker or scheduler service is included. For the frontend: `cd frontend && npm ci && npm run dev`; set `VITE_API_URL` if the API is not at `http://localhost:5000/api`. Run `npm run build` to verify the production bundle.

## Tests and database validation

Run local SQLite tests from the repository root with `cd backend && python -m pytest -v`. Test configuration sets test-only JWT/QR secrets before importing the Flask app and uses SQLite in memory by default. To use another test database, set `TEST_DATABASE_URL`; pytest deliberately ignores `DATABASE_URL` in test mode. Never point this variable at production.

PostgreSQL 16 integration CI uses a disposable service and database named `milkroute_test`. Locally, set `APP_ENV=testing`, `TEST_DATABASE_URL=postgresql+psycopg://<user>:<password>@127.0.0.1:5432/milkroute_test`, then run `flask --app app db upgrade`, `python scripts/validate_postgres_schema.py`, and `python -m pytest -v tests/test_postgres_integration.py` from `backend/`. Test URL validation rejects remote PostgreSQL hosts and local PostgreSQL database names without a `_test` suffix. SQLite remains available for fast unit tests but does not verify row locks or PostgreSQL constraints. Never point test settings at production.

Alembic/Flask-Migrate revisions are under `backend/migrations/versions/`; validate the revision graph with `python scripts/validate_migrations.py` and check model drift with `flask --app app db check`. The initial PostgreSQL baseline is only for an empty database. The old MySQL `schema.sql` and manual SQL patch are retained as legacy artifacts and are not PostgreSQL migrations or a safe upgrade path.

GitHub Actions CI is defined in `.github/workflows/ci.yml`. It runs SQLite tests, disposable PostgreSQL migrations/schema/integration checks, production-secret validation, `npm ci`, and the Vite production build. CI credentials are disposable and are not production credentials. Workflow actions are pinned to immutable commit SHAs.

## College review site and demo accounts

The project owner supplied this public frontend URL: [milk-dairy-management-xi.vercel.app](https://milk-dairy-management-xi.vercel.app/). The deployed page/API connection and demo logins have **not** been verified from this repository. The demo accounts below work only when the site is configured for review mode and points to a separate, migrated, synthetic demo database that has been seeded.

| Role | Demo login | Password |
|---|---|---|
| Admin — full synthetic workspace oversight | `admin@example.test` | `DemoAdmin!234` |
| Delivery executive — North route | `executive1@example.test` | `DemoExec!1234` |
| Delivery executive — South route | `executive2@example.test` | `DemoExec!2234` |
| Customer — sample customers 1–10 | `customer1@example.test` through `customer10@example.test` | `DemoCustomer!234` |

These are **shared, editable reviewer accounts**, not private accounts. All records are fictional; reviewers can change the same dataset and the owner may reset it by recreating the dedicated demo database. Never use these credentials on production or enter real personal, delivery, or payment information. No real payment is processed by this project.

### Configure the isolated review demo

1. Create a separate Supabase staging/demo project. Never point the reviewer seed at production.
2. Use [`render.demo.yaml`](render.demo.yaml) for the demo API. Set both `DATABASE_URL` and `DEMO_DATABASE_URL` to the same staging connection string in Render. Set unique strong `JWT_SECRET_KEY` and `QR_SECRET` values and the exact Vercel origin in `FRONTEND_ORIGIN`.
3. Apply the reviewed PostgreSQL baseline to the empty demo database only after its disposable-database validation succeeds. Then, in the Render Shell, set `ALLOW_DEMO_SEED=true` and run `python seed.py` from the backend service root. The seed command requires `APP_ENV=staging`, explicit demo consent, matching demo/database URLs, and an already migrated schema; it refuses production and never creates tables.
4. Set Vercel Preview `VITE_API_URL` to the demo API URL ending in `/api` and `VITE_REVIEW_DEMO=true`. The review login panel will let visitors fill the public demo credentials. Never set review mode on a frontend connected to production data.

The demo seed provides records for all three roles, customers/addresses, products and stock movements, active/paused/cancelled subscriptions, completed/pending/failed deliveries, orders, itemized paid/partial/unpaid invoices, payment records, complaints, supplier receipts, notifications, and audit history. The seed and its database behavior have not yet been integration-tested against PostgreSQL, so do not announce the credentials as live until staging verification passes.

## Backend API

The full endpoint inventory, role requirements, request shapes, idempotency headers, exports, and current tax/payment policy are documented in [`backend/API.md`](backend/API.md). API business dates use Asia/Kolkata. Protected requests require a bearer access token; all ownership and role checks run on the server. Financial and stock operations use database transactions and write audit/ledger records.

## Environment variables

Use `.env.example` for local development, `backend/.env.test.example` for tests, and `backend/.env.production.example` as a provider-side setup checklist (never deploy that file). `APP_ENV`, `DATABASE_URL` (application SQLAlchemy URL), optional direct `MIGRATION_DATABASE_URL` (only for manually invoked migration operations), `TEST_DATABASE_URL` (tests only), `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`, `JWT_SECRET_KEY`, `QR_SECRET`, and `FRONTEND_ORIGIN` configure the API. `VITE_API_URL` is public frontend configuration only. In-app notifications are persisted. Optional email notifications require separate SMTP credentials and remain disabled by default. Never commit secrets.

Deployment templates and staging/backup/restore procedures are in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md). Staging has not been deployed or verified; see [`docs/STAGING_VERIFICATION.md`](docs/STAGING_VERIFICATION.md). Production SQLite is rejected and migrations must be reviewed and applied under an approved deployment plan.

## Scope notes

Tax and discount values remain zero until rates are defined by the approved synopsis; no payment gateway is connected. Payment endpoints record received transactions only. PDF invoices are generated on demand. The frontend remains a separate project and may not expose every backend operation yet. Tests include unit and integration coverage for implemented API workflows; see the Phase 2 handoff for actual execution status and outstanding environment limitations.

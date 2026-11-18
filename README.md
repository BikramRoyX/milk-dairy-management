# Milk Dairy Management and Home Delivery System

Application brand: **Milkroute**.

Flask and React implementation of the IGNOU BCSP-064 report scope: customer subscriptions, area-assigned delivery schedule, expiring signed QR confirmation, monthly bills and payment records, transactional inventory, complaints, analytics, CSV/XLSX/PDF reports, suppliers and purchase receipts.

## Stack and structure

Python/Flask, SQLAlchemy, PostgreSQL (Psycopg 3), Alembic/Flask-Migrate, JWT, bcrypt, optional Celery/Redis, React 18, Vite, Tailwind CSS, React Router, Axios, React Hook Form, Recharts, Lucide React, and pytest. Backend code is under `backend/` (`routes/`, `services/`, `tests/`, `migrations/`). The role-based React/Vite frontend is under `frontend/`.

## Setup

Requirements: Python 3.11, Node.js 24, PostgreSQL 16+, and Redis 7 only when running Celery jobs. Create a local disposable database named `milkroute_dev`, set `DATABASE_URL` in an ignored local `.env`, and apply the versioned schema with `cd backend && flask --app app db upgrade`. The initial revision refuses to run over a database that already contains application tables. Copy `backend/.env.development.example` to `backend/.env`, set `APP_ENV=development`, and provide distinct random values of at least 32 characters for `JWT_SECRET_KEY` and `QR_SECRET`. The application refuses to start when secrets are missing, reused, too short, or known placeholders. `.env` is ignored by git. Optional email delivery requires SMTP settings and `EMAIL_NOTIFICATIONS_ENABLED=true`; in-app notifications work without SMTP. Create and activate a Python virtual environment, then run `pip install -r backend/requirements.txt`. Demo data is optional and fictional: only after migrating a disposable non-production database, set `ALLOW_DEMO_SEED=true` in that shell and run `python backend/seed.py`; the seed command refuses production and never creates tables. Start the API with `cd backend && flask --app app run`. Start Celery worker and scheduler with `cd backend && celery -A tasks.celery worker -l info` and `cd backend && celery -A tasks.celery beat -l info`. For the frontend: `cd frontend && npm ci && npm run dev`; set `VITE_API_URL` if the API is not at `http://localhost:5000/api`. Run `npm run build` to verify the production bundle.

## Tests and database validation

Run local SQLite tests from the repository root with `cd backend && python -m pytest -v`. Test configuration sets test-only JWT/QR secrets before importing the Flask app and uses SQLite in memory by default. To use another test database, set `TEST_DATABASE_URL`; pytest deliberately ignores `DATABASE_URL` in test mode. Never point this variable at production.

PostgreSQL 16 integration CI uses a disposable service and database named `milkroute_test`. Locally, set `APP_ENV=testing`, `TEST_DATABASE_URL=postgresql+psycopg://<user>:<password>@127.0.0.1:5432/milkroute_test`, then run `flask --app app db upgrade`, `python scripts/validate_postgres_schema.py`, and `python -m pytest -v tests/test_postgres_integration.py` from `backend/`. Test URL validation rejects remote PostgreSQL hosts and local PostgreSQL database names without a `_test` suffix. SQLite remains available for fast unit tests but does not verify row locks or PostgreSQL constraints. Never point test settings at production.

Alembic/Flask-Migrate revisions are under `backend/migrations/versions/`; validate the revision graph with `python scripts/validate_migrations.py` and check model drift with `flask --app app db check`. The initial PostgreSQL baseline is only for an empty database. The old MySQL `schema.sql` and manual SQL patch are retained as legacy artifacts and are not PostgreSQL migrations or a safe upgrade path.

GitHub Actions CI is defined in `.github/workflows/ci.yml`. It runs SQLite tests, legacy MySQL 8 integration checks, disposable PostgreSQL migrations/schema/integration checks, production-secret validation, `npm ci`, and the Vite production build. CI credentials are disposable and are not production credentials. Workflow actions are pinned to immutable commit SHAs.

## Fake demo logins

After migrating a disposable non-production database, set `ALLOW_DEMO_SEED=true` and run `python backend/seed.py`: admin `admin@example.test` / `DemoAdmin!234`; executives `executive1@example.test` / `DemoExec!1234` and `executive2@example.test` / `DemoExec!2234`; customers `customer1@example.test` through `customer10@example.test` / `DemoCustomer!234`. The seed command refuses `APP_ENV=production`; these shared credentials and fictional records must never be used on a production service.

## Backend API

The full endpoint inventory, role requirements, request shapes, idempotency headers, exports, and current tax/payment policy are documented in [`backend/API.md`](backend/API.md). API business dates use Asia/Kolkata. Protected requests require a bearer access token; all ownership and role checks run on the server. Financial and stock operations use database transactions and write audit/ledger records.

## Environment variables

Use `.env.example` for local development, `backend/.env.test.example` for tests, and `backend/.env.production.example` as a provider-side setup checklist (never deploy that file). `APP_ENV`, `DATABASE_URL` (application SQLAlchemy URL), optional direct `MIGRATION_DATABASE_URL` (only for manually invoked migration operations), `TEST_DATABASE_URL` (tests only), `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`, `JWT_SECRET_KEY`, `QR_SECRET`, `CELERY_ENABLED`, `REDIS_URL`, `FRONTEND_ORIGIN`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM`, and optional `SENTRY_DSN` configure the API. `VITE_API_URL` is public frontend configuration only. In-app notifications are persisted; email requires SMTP. Never commit secrets.

Deployment templates and staging/backup/restore procedures are in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md). Staging has not been deployed or verified; see [`docs/STAGING_VERIFICATION.md`](docs/STAGING_VERIFICATION.md). Production SQLite is rejected and migrations must be reviewed and applied under an approved deployment plan.

## Scope notes

Tax and discount values remain zero until rates are defined by the approved synopsis; no payment gateway is connected. Payment endpoints record received transactions only. PDF invoices are generated on demand. The frontend remains a separate project and may not expose every backend operation yet. Tests include unit and integration coverage for implemented API workflows; see the Phase 2 handoff for actual execution status and outstanding environment limitations.

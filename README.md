# Milk Dairy Management and Home Delivery System

Application brand: **MilkRoute**.

Flask and React implementation of the IGNOU BCSP-064 report scope: customer subscriptions, area-assigned delivery schedule, expiring signed QR confirmation, monthly bills and payment records, transactional inventory, complaints, analytics, CSV/XLSX/PDF reports, suppliers and purchase receipts.

## Stack and structure

Python/Flask, SQLAlchemy, MySQL, JWT, bcrypt, Celery/Redis, React 18, Vite, Tailwind CSS, React Router, Axios, React Hook Form, Recharts, Lucide React, and pytest. Backend code is under `backend/` (`routes/`, `services/`, `tests/`, `schema.sql`). The role-based React/Vite frontend is under `frontend/`.

## Setup

Requirements: Python 3.11, Node.js 24, MySQL 8, and Redis 7 only when running Celery jobs. Create the database schema with `mysql -u root -p < backend/schema.sql`. Copy `.env.example` to `.env`, set `APP_ENV=development`, and provide distinct random values of at least 32 characters for `JWT_SECRET_KEY` and `QR_SECRET`. The application refuses to start when secrets are missing, reused, too short, or known placeholders. `.env` is ignored by git. Optional email delivery requires SMTP settings and `EMAIL_NOTIFICATIONS_ENABLED=true`; in-app notifications work without SMTP. Create and activate a Python virtual environment, then run `pip install -r backend/requirements.txt`. Run `python backend/seed.py` for fake demo data only. Start the API with `cd backend && flask --app app run`. Start Celery worker and scheduler with `cd backend && celery -A tasks.celery worker -l info` and `cd backend && celery -A tasks.celery beat -l info`. For the frontend: `cd frontend && npm ci && npm run dev`; set `VITE_API_URL` if the API is not at `http://localhost:5000/api`. Run `npm run build` to verify the production bundle.

## Tests and database validation

Run local SQLite tests from the repository root with `cd backend && python -m pytest -v`. Test configuration sets test-only JWT/QR secrets before importing the Flask app and uses SQLite in memory by default. To use another test database, set `TEST_DATABASE_URL`; pytest deliberately ignores `DATABASE_URL` in test mode. Never point this variable at production.

The MySQL 8 integration workflow uses a disposable service. To reproduce the schema check locally, use an empty throwaway database named `dairy`, set `TEST_DATABASE_URL=mysql+pymysql://<test-user>:<test-password>@127.0.0.1:3306/dairy`, apply `backend/schema.sql`, and run `python backend/scripts/validate_mysql_schema.py` followed by `python -m pytest -v`. The schema validator refuses non-local hosts and any database name other than `dairy`. Never point it at production.

This repository currently has no Alembic/Flask-Migrate history. CI reports that migration execution is not applicable and validates the checked-in MySQL base schema against SQLAlchemy table and column metadata instead. Add and review a migration system before introducing future schema revisions.

GitHub Actions CI is defined in `.github/workflows/ci.yml`. It runs SQLite tests, MySQL 8 schema/integration checks, production-secret validation, `npm ci`, and the Vite production build. CI credentials are disposable and are not production credentials. Workflow actions are pinned to immutable commit SHAs.

## Fake demo logins

After running the seed script: admin `admin@example.test` / `DemoAdmin!234`; executives `executive1@example.test` / `DemoExec!1234` and `executive2@example.test` / `DemoExec!2234`; customers `customer1@example.test` through `customer10@example.test` / `DemoCustomer!234`. Demo credentials are not production credentials.

## Backend API

The full endpoint inventory, role requirements, request shapes, idempotency headers, exports, and current tax/payment policy are documented in [`backend/API.md`](backend/API.md). API business dates use Asia/Kolkata. Protected requests require a bearer access token; all ownership and role checks run on the server. Financial and stock operations use database transactions and write audit/ledger records.

## Environment variables

Use `.env.example` for local development, `backend/.env.test.example` for tests, and `backend/.env.production.example` as a provider-side setup checklist (never deploy that file). `APP_ENV`, `DATABASE_URL` (application SQLAlchemy URL), `TEST_DATABASE_URL` (tests only), `JWT_SECRET_KEY`, `QR_SECRET`, `CELERY_ENABLED`, `REDIS_URL`, `FRONTEND_ORIGIN`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM`, and optional `SENTRY_DSN` configure the API. `VITE_API_URL` is public frontend configuration only. In-app notifications are persisted; email requires SMTP. Never commit secrets.

Deployment templates and staging/backup/restore procedures are in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md). Staging has not been deployed or verified; see [`docs/STAGING_VERIFICATION.md`](docs/STAGING_VERIFICATION.md). Production SQLite is rejected and migrations must be reviewed and applied under an approved deployment plan.

## Scope notes

Tax and discount values remain zero until rates are defined by the approved synopsis; no payment gateway is connected. Payment endpoints record received transactions only. PDF invoices are generated on demand. The frontend remains a separate project and may not expose every backend operation yet. Tests include unit and integration coverage for implemented API workflows; see the Phase 2 handoff for actual execution status and outstanding environment limitations.

# MilkRoute Technical Documentation

**Official project title:** Milk Dairy Management and Home Delivery System  
**Application brand:** MilkRoute  
**Project context:** IGNOU BCA BCSP-064

## Architecture

- **Frontend:** React 18, Vite, React Router, Axios, React Hook Form, Recharts and Lucide. The Vite build produces static assets in `frontend/dist`; `VITE_API_URL` is public configuration.
- **Backend:** Flask application factory in `backend/app.py`; REST routes under `backend/routes`; SQLAlchemy models and database extension; JWT authentication and role/ownership enforcement.
- **Database:** Supabase PostgreSQL is the target production engine through Psycopg 3 and SQLAlchemy. Alembic/Flask-Migrate holds the versioned schema. SQLite remains a fast unit-test option; disposable PostgreSQL is required for relational integration checks. Production configuration rejects SQLite and requires TLS for remote PostgreSQL.
- **Scheduled operations:** Delivery schedule generation is available to administrators and as a retry-safe one-shot command; monthly billing is manually triggered from the admin interface or one-shot command. No separate scheduler/worker or Redis service is required or configured.
- **Documents:** PDF/QR outputs are generated in memory. The present application has no upload route and no persistent filesystem requirement for generated outputs.
- **Deployment templates:** Render API service in repository `render.yaml`; Vercel static/SPA configuration in `frontend/vercel.json`.

## Application startup and configuration

The Flask application loads `Config`, validates secrets/runtime requirements, configures single-origin CORS, initializes SQLAlchemy/JWT/Alembic, registers API blueprints and health endpoints. Production secrets must be distinct, non-placeholder values of at least 32 characters. The target production configuration uses a PostgreSQL URI and HTTPS `FRONTEND_ORIGIN`. Configuration templates are in the repository root and `backend/.env.*.example`; copy real settings to a local ignored `.env` or provider secret manager, never into source control.

`GET /api/health/live` and legacy `GET /api/health` are process liveness checks. `GET /api/health/ready` executes `SELECT 1` and returns HTTP 503 when the database is unavailable. These endpoints have not been probed on a deployed service.

Production Flask logs use JSON fields for timestamp, level, logger, message and exception. Do not include credentials/tokens or customer payment details in logs. Render service logs and readiness endpoints are the configured operational visibility; no separate error-monitoring vendor is configured.

## Authentication and role model

Roles are `ADMIN`, `CUSTOMER`, and `DELIVERY`. Access tokens are bearer JWTs; tokens expire after eight hours and revocation/auth-version checks are performed server-side. The frontend currently keeps the token in `sessionStorage`. The API enforces role permissions and object ownership independently of route visibility. See `backend/API.md` for each endpoint's access matrix. Static review is not a substitute for IDOR/authorization runtime tests.

## Business workflows and data integrity

- Orders, payments, stock restocks/adjustments/receipts and QR delivery completion use idempotency keys or terminal state/uniqueness checks as documented in `backend/API.md`.
- Admins can generate a delivery schedule with `POST /api/deliveries/generate`; monthly billing is manually triggered through the admin API. Both workflows are also available as one-shot maintenance commands and use idempotency safeguards. No background worker or recurring scheduler is configured.
- QR validation checks signature, expiry, assignment and replay state before recording completion; inventory change is part of the completion transaction.
- Manual payment records update invoice balances; no payment gateway is configured.
- Tax/discount values remain zero pending approved business rates.
- Business schedule dates use Asia/Kolkata; timestamps are stored in UTC-aware form where implemented.

The behaviors above are source-level implementation observations. Backend tests and PostgreSQL workflows could not execute in this environment because required Python dependencies and a disposable PostgreSQL service were unavailable.

## API inventory

The detailed route/method/role/request inventory is in [`backend/API.md`](../backend/API.md). Route families include:

| Family | Prefix | Main use |
|---|---|---|
| Authentication/staff | `/api/auth` | Registration, login, logout, reset, delivery staff |
| Customers | `/api/customers` | Admin/customer profiles and addresses |
| Products | `/api/products` | Catalogue and product administration |
| Orders | `/api/orders` | Customer orders and admin status transitions |
| Subscriptions | `/api/subscriptions` | Recurring plan management |
| Deliveries | `/api/deliveries` | Assignment, schedule, QR, exceptions and history |
| Billing | `/api/bills` | Invoices, PDF and manual payment records |
| Inventory | `/api/inventory` | Stock ledger, restock, adjustment and supplier receipt |
| Suppliers | `/api/suppliers` | Supplier and purchase workflows |
| Complaints | `/api/complaints` | Customer complaint and admin resolution |
| Analytics/reports | `/api/analytics`, `/api/reports` | Admin summaries and exports |
| Notifications | `/api/notifications` | In-app notifications |
| Health | `/api/health` | Liveness/readiness |

## Database schema and migration status

SQLAlchemy models are in `backend/models.py`; `backend/migrations/versions/` contains a PostgreSQL-only fresh-database baseline managed by Flask-Migrate/Alembic. `backend/scripts/validate_migrations.py` checks the revision graph, and `backend/scripts/validate_postgres_schema.py` compares PostgreSQL catalog objects with model metadata. The baseline rejects existing application tables and does not import legacy MySQL records. Neither migration execution nor schema comparison has yet passed on a disposable PostgreSQL server in this environment. Do not apply the baseline to an existing database. Existing MySQL data requires a separate reviewed export/import mapping and reconciliation plan.

The MySQL schema validator compares selected model/schema properties (tables, columns, unique constraints and foreign keys). It does not currently validate all indexes/check constraints. MySQL validation did not run in the release audit because the MySQL client/service and SQLAlchemy dependency were unavailable.

## Development and validation commands

Typical local commands:

```text
cd backend
python -m pip install -r requirements.txt
python -m pytest -v
```

```text
cd frontend
npm ci
npm run build
```

For safe MySQL validation, use a disposable database named `dairy` on local MySQL 8, apply the schema only to that empty disposable database, then run the validator/tests as described in `README.md`. Never set test URLs to production.

Earlier release-audit outcomes and the current PostgreSQL implementation validation are recorded separately in [`TEST_REPORT.md`](TEST_REPORT.md) and [`FINAL_RELEASE_REPORT.md`](FINAL_RELEASE_REPORT.md). A PostgreSQL CI job now provisions only a disposable database and checks migration upgrade/downgrade plus model/transaction coverage; its workflow has not been executed from this local worktree.

## Deployment, monitoring, backup and recovery

Follow [`DEPLOYMENT.md`](DEPLOYMENT.md) for environment separation, Render/Vercel setup, secret handling, HTTPS/domain steps, health checks, monitoring, managed database backups, restore drill and rollback. No provider resource, staging/production URL, backup or restore test is currently verified.

## Security and known limitations

See [`SECURITY_REVIEW.md`](SECURITY_REVIEW.md) and [`KNOWN_ISSUES.md`](KNOWN_ISSUES.md). High-severity release blockers include missing migrations and unavailable backend/frontend/MySQL test evidence; previous npm audit output included unresolved high-severity findings. There is no browser E2E runner, no production deployment evidence, and no completed staging verification.

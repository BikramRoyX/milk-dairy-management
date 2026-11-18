# MilkRoute Deployment Guide

This guide prepares the **Milk Dairy Management and Home Delivery System** for a Vercel frontend and a Render Flask API. It does not claim that any cloud resource exists. The deployment must go to staging first; production requires a separate explicit approval after staging verification.

## Current readiness and deployment blockers

- Alembic/Flask-Migrate is configured under `backend/migrations/`. The first PostgreSQL baseline only applies to an empty database and refuses to run if application tables already exist. The MySQL `backend/schema.sql` and manual SQL patch are legacy artifacts; neither is a PostgreSQL upgrade path. Do not run the baseline on an existing database.
- The Render blueprint intentionally has no `preDeployCommand` for migrations. Apply only reviewed, backward-compatible migrations through a separately approved deployment procedure after backup and staging validation.
- A Supabase project, staging URL, domains, credentials, and provider alert configuration have not been selected/configured. See [STAGING_VERIFICATION.md](STAGING_VERIFICATION.md); staging E2E is not complete.
- No external background-job service is configured. Administrators can generate delivery schedules from the dashboard and issue one-shot billing/schedule commands.
- Invoices and QR images are generated on demand and returned from memory. The current code has no user upload workflow and does not depend on durable local file storage. If attachments are added later, use object storage with private access and signed download links; never rely on an ephemeral web-instance disk.

## Configuration files

- `backend/.env.development.example`: local development template.
- `backend/.env.test.example`: test-only secrets and database template.
- `backend/.env.production.example`: documentation template; do not copy into a deployment artifact or commit real values.
- `frontend/.env.example`: local Vite API URL. In Vite, `VITE_*` values are embedded in public browser assets; put only a public HTTPS API URL there, never credentials or signing secrets.
- `render.yaml`: Render Python web service blueprint. Add secret values in the Render dashboard, not YAML. Its `sync: false` variables are prompted/configured per environment.
- `frontend/vercel.json`: Vite static output and SPA route rewrite.

## Staging deployment sequence

1. Create a dedicated staging project/environment on each provider. Use a separate Supabase PostgreSQL project/database with TLS, a least-privilege app role and synthetic data only. Do not connect staging to production data.
2. Apply and validate reviewed Alembic revisions on a disposable PostgreSQL instance first. The baseline is for a fresh schema only; any retained MySQL data needs a separate inventory, backup, conversion and row-level reconciliation plan.
3. Create a Render Blueprint from `render.yaml`. Configure `DATABASE_URL` using the actual Supabase connection string and URL-encode reserved password characters. For a persistent Render backend, prefer direct Supabase connectivity where the network supports it; otherwise use Supabase session pooling. Require TLS (`sslmode=require` or stronger). The app keeps prepared statements disabled for pool compatibility and uses bounded SQLAlchemy pools. Configure distinct, randomly generated `JWT_SECRET_KEY` and `QR_SECRET` values (at least 32 characters), and set `FRONTEND_ORIGIN` to the exact HTTPS staging frontend origin.
4. The app rejects production SQLite, weak/reused secrets, wildcard/local CORS and remote PostgreSQL URLs without TLS. `/api/health/live` checks process liveness; `/api/health/ready` checks PostgreSQL. The web service blueprint uses readiness as its health check.
5. Create a Vercel project rooted at `frontend/`, build with `npm run build`, output `dist`, and define `VITE_API_URL` as the exact staging API base URL ending in `/api`. Vite variables are public. Add that Vercel origin to the backend CORS allowlist via `FRONTEND_ORIGIN`.
6. Configure provider-managed HTTPS and attach custom domains only after DNS ownership verification. Update the frontend environment variable and backend CORS origin to the final HTTPS origins, redeploy, then test certificate validity and browser API calls. Do not use HTTP origins outside local development.
7. Deploy staging and record actual URLs and deployment IDs in [STAGING_VERIFICATION.md](STAGING_VERIFICATION.md). Run health/readiness checks, migrations on the disposable DB, and end-to-end cases for admin, customer and delivery executive. Verify role boundaries, recurring delivery idempotency, QR expiry/replay, invoice totals/payment records, rollback behavior and Asia/Kolkata scheduling. Do not create production accounts/data as test fixtures.
8. Only after staging passes, produce a reviewed production deployment plan and request explicit approval before applying it.

## College demonstration with real visitors

The public site supports customer self-registration: `/api/auth/register` only creates `CUSTOMER` accounts. Administrator and delivery accounts remain controlled by an administrator; there is no public staff/admin registration route. Product pages use the database-backed catalog, so a new empty database will show its real empty state until the owner creates products. The demo seed is fictional and disabled in production.

Public registration is rate-limited to 20 attempts per IP per 15 minutes by default; password-reset requests are limited to five per IP per 15 minutes (`REGISTER_MAX_ATTEMPTS`, `PASSWORD_RESET_MAX_ATTEMPTS`, and `LOGIN_WINDOW_SECONDS`). On Render the app uses Cloudflare's `CF-Connecting-IP` value; locally it uses the socket address. Verify that header on the deployed service and consider shared campus/mobile NAT behavior when setting limits. [Render client IP guidance](https://render.com/articles/how-render-handles-ddos-attacks)

After the PostgreSQL baseline has passed on a disposable database and has been reviewed for the new empty staging database:

1. Create a separate Supabase staging project. In **Connect**, copy the connection string for the connection mode selected for Render. The direct URL is best for a persistent backend when the network supports IPv6; the shared **Session pooler** on port `5432` is the IPv4-compatible alternative. Use Supabase's exact host and username; do not construct the pooler host. URL-encode reserved characters in the password and require TLS. [Supabase connection options](https://supabase.com/docs/guides/database/connecting-to-postgres)
2. Create a Render web service from this repository and the branch selected for staging. Use root directory `backend`, build command `pip install -r requirements.txt`, start command `gunicorn --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 60 app:app`, and health path `/api/health/ready`. The checked-in `render.yaml` contains these settings. Put the Supabase URL and unique JWT/QR signing secrets into Render's encrypted Environment settings, not GitHub or Vercel. [Render environment variables](https://render.com/docs/configure-environment-variables)
3. Use only the fresh, empty staging database for the reviewed Alembic baseline. Do not point the baseline at a database with existing tables or customer data. Migration checks are not yet complete in the current development environment; no migration has been run on Supabase.
4. In the authenticated Render Shell for staging, after the database is migrated and `APP_ENV=production` and the strong secrets are set, run `python scripts/bootstrap_admin.py` from the service root. The script asks for explicit confirmation, creates only the first administrator, refuses non-PostgreSQL databases or an existing administrator, serializes concurrent invocations, and never displays the password. Do not run the demo seed in production or on a real-user database.
5. Sign in as that administrator and add the actual products, prices and opening inventory. Create delivery staff only for people who have agreed to use the system. Share the public site URL; customers can then register as customers. No sample product/customer records are inserted automatically.
6. In the GitHub-connected Vercel project's Settings, set Root Directory to `frontend`. Keep the repository's build command/output (`npm run build`, `dist`). Add `VITE_API_URL` to the **Preview** environment using the actual HTTPS staging Render API URL ending in `/api`; it is public browser configuration, not a secret. Set `VITE_API_URL` for Production only when the production API exists and production release is approved. Redeploy after changing Vercel variables. [Vercel environment variables](https://vercel.com/docs/environment-variables)
7. Set Render's `FRONTEND_ORIGIN` to the exact deployed staging frontend origin (scheme and host only; no path). Do not use a wildcard. The API allows one configured origin, so choose a stable staging domain/alias for browser testing and update this value if that origin changes.
8. Configure SMTP variables in Render if users need password-reset email. Without SMTP, password-reset requests do not deliver a reset token. The payment API records manually received payments; it does not collect online payments.

The bootstrap script and provider templates prepare the setup; they do not prove a successful connection. Record the actual service URLs and test `/api/health/live`, `/api/health/ready`, public registration/login, product listing, CORS, and administrator-created catalog before inviting general users. Keep the college demo/staging data separate from production records.

### Pre-populated reviewer sandbox

For a guided review where the reviewer needs one-click access to all modules, use a **separate seeded demo environment**, not the real-user database. `render.demo.yaml` defines a staging API and keeps `ALLOW_DEMO_SEED=false` by default. Create a separate empty Supabase demo project, use it for both `DATABASE_URL` and `DEMO_DATABASE_URL`, validate/apply the PostgreSQL baseline only after disposable PostgreSQL testing, and run `python seed.py` from the backend service root with `ALLOW_DEMO_SEED=true`. The seed refuses production, checks that the explicit demo URL matches the application URL, and only accepts a hosted PostgreSQL database when `APP_ENV=staging`.

The dataset is synthetic and covers all roles and major review screens: customers/addresses, products, opening stock and receipts, active/paused/cancelled subscriptions, skipped/completed/pending/failed deliveries, orders, paid/partial/unpaid itemized bills, manually recorded payments, complaints, suppliers, in-app notifications, and audit rows. `frontend/.env.review.example` shows the public Vercel build settings. Set `VITE_REVIEW_DEMO=true` only for a frontend pointing at that isolated demo API; it reveals shared editable demo credentials in the login screen. Anyone with those credentials can change the synthetic records. Never enable that UI against a production database. The credentials and seeded PostgreSQL workflow are not verified live yet; follow [STAGING_VERIFICATION.md](STAGING_VERIFICATION.md) before sharing them broadly.

Render Blueprints support a checked-in YAML service definition and health check path; HTTP health checks can gate deployment traffic. Vercel configuration supports the static output directory and SPA rewrites. See [Render Blueprint reference](https://render.com/docs/blueprint-spec), [Render health checks](https://render.com/docs/health-checks), and [Vercel project configuration](https://vercel.com/docs/project-configuration/vercel-json).

## Secrets and environment separation

Use separate provider environments and independent secrets for development, tests, staging and production. Store production/staging values only in the provider's encrypted environment-variable manager. Rotate JWT/QR secrets with an explicit token invalidation/reverification plan. Restrict dashboard access and audit secret changes. Never put database credentials, SMTP passwords, JWT keys, or QR keys in frontend variables or source control.

The target production configuration uses a PostgreSQL SQLAlchemy URL and a specific HTTPS frontend origin. Remote PostgreSQL URLs default to TLS-required mode and a 10-second connect timeout. The app uses a small configurable SQLAlchemy pool; size it according to Render worker/thread counts and the Supabase connection limit. Optional email requires an SMTP provider and credentials configured server-side; it is disabled by default and is not included in the selected hosting stack.

## Jobs, timezone and worker operations

No external scheduler or worker is configured. Admins can generate delivery schedules through the dashboard. Use one-shot commands in Render Shell only when needed: `python tasks.py schedule --date YYYY-MM-DD` and `python tasks.py billing --month MM --year YYYY`. All schedule dates use the `Asia/Kolkata` business calendar and operations are idempotent. Automating these commands would require a separately configured Render Cron service; it is intentionally not provisioned here.

## Persistent data, backups and restore

Database durability belongs to the selected managed Supabase PostgreSQL project. Before go-live, verify the selected plan's backup and point-in-time recovery features; record actual retention, RPO/RTO, encryption, access owners, and billing tier in the operations runbook. No backup schedule or external backup storage is configured in this project; backup and restore remain release blockers. Never store backup files in the API container filesystem or commit them.

Restore procedure:

1. Announce maintenance and stop writes for the affected environment.
2. Select a provider snapshot or encrypted logical backup and restore it to a **new isolated database**, not over the source. Obtain the endpoint and credentials from the provider secret manager.
3. Restore a PostgreSQL backup to a **new isolated database** with provider-supported restore tooling or `pg_restore`/`psql` as appropriate for the dump format. Obtain endpoint and credentials from the secret manager; do not put secrets in shell history. Validate the restore before changing any application connection.
4. Validate schema/version, row counts, foreign-key consistency and representative customer/order/invoice/delivery records. Run application readiness and a read-only smoke test against the restored database.
5. Record snapshot/export ID, timestamps, operators and measured recovery time. Repoint staging first. Production recovery requires an approved incident change, tested rollback path and DNS/secret update plan.

No backup policy or restore has been executed yet because the database provider is not selected. Before release, run a restore drill and document observed RPO/RTO.

## Monitoring and operations

- Send application logs to provider log drains. Production Flask logs are JSON with timestamp, severity, logger and message; protect log access and retention. Do not log credentials, auth tokens, QR payloads or payment details.
- Configure an external uptime monitor for `GET /api/health/ready`, with a reasonable alert threshold and incident contact; use `/api/health/live` only for process-level monitoring. Add SSL expiry alerts for custom domains.
- Monitor PostgreSQL availability/connections/storage, HTTP 5xx/latency, Render deployment logs, and backup completion. Configure provider-native alerts where available.
- Deployment automation may build and deploy staging from the approved branch. Keep production deployment manual with an approval gate; never make schema migration a blind automatic deploy step.

## Rollback

For an application-only failure, roll back to the last healthy immutable deployment and verify readiness and role workflows. Database changes must use an expand/contract migration compatible with both app versions; prefer a forward fix when data transformations make downgrade unsafe. Do not automatically drop columns/tables or restore a backup over a live production DB. Record the change, backup reference and recovery decision.

# Milkroute Deployment Guide

**Official academic title:** Milk Dairy Management and Home Delivery System
**Application brand:** Milkroute

## Target architecture

- GitHub: source and CI.
- Vercel: React/Vite frontend.
- Render: Flask API.
- MySQL 8: synopsis database engine and CI target. TiDB Cloud Starter can be used for an inexpensive review instance because it accepts MySQL protocol, but it is TiDB rather than MySQL 8 itself. Confirm acceptability with the evaluator.
- Redis/Celery: optional scheduler and background worker; jobs remain inactive until a Redis broker and worker/beat process are provisioned.
- SMTP: optional outbound email; no SMTP account is configured by this repository.

## Verified state from this source copy

The current working copy is the Git checkout on `copilot/functional-dairyflow-app`. Source configuration is present, but no Render API or TiDB database has been connected from this workspace. The owner's Vercel URL could not be accessed by the available web verifier. Connection values, CA certificate, and service credentials must be configured privately in provider dashboards.

## Create a review database

1. Create a new TiDB Cloud Starter resource in **MySQL-compatible** mode, or use an isolated MySQL 8 instance. Never use production data for demo accounts or tests.
2. In TiDB, open **Connect** and copy the assigned host, port, username and database. Use port `4000` and include any account prefix exactly as shown by TiDB.
3. Use this SQLAlchemy URL shape in Render's private environment settings:

   `mysql+pymysql://USER:URL_ENCODED_PASSWORD@HOST:4000/DATABASE_NAME`

   URL-encode special characters in the username/password as required by SQLAlchemy. Do not paste the full URL into chat or commit it.
4. Enable TLS. Obtain the CA certificate from TiDB's connection instructions. Upload it to Render as a secret file and set `DB_SSL_CA` to the resulting absolute file path. Set `DB_SSL_ENABLED=true`.
5. Set `DATABASE_URL` and `DEMO_DATABASE_URL` to the same URL only for the dedicated demo database. `ALLOW_DEMO_SEED` must remain false except during the explicitly planned initial seed.
6. Do not create application tables manually. Apply the checked-in migration only to an empty review database after reviewing the target connection.

The TiDB connection details are private. Keep them in Render's environment/secrets, not Vercel, GitHub Actions logs, or source files.

## Render API

Use `render.yaml` or `render.demo.yaml`, with `backend/` as the service root, `pip install -r requirements.txt` as the build command, and Gunicorn as the web start command. The Render blueprint does not run database migrations automatically.

Required environment settings:

- `APP_ENV=staging` for the isolated review service; use production only after approval.
- `DATABASE_URL` using `mysql+pymysql`.
- Independent random `JWT_SECRET_KEY` and `QR_SECRET` values, each at least 32 characters.
- `FRONTEND_ORIGIN` set to the exact HTTPS Vercel origin.
- `DB_SSL_ENABLED=true`; set `DB_SSL_CA` to the TiDB CA secret-file path.
- Pool settings sized to the database plan's connection limit.

Optional services:

- Email: configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, and `SMTP_FROM`, then set `EMAIL_NOTIFICATIONS_ENABLED=true`. Startup validation requires host and sender when email is enabled. Test delivery with a non-sensitive review account before sharing the site.
- Scheduled work: configure `CELERY_ENABLED=true` and a private `REDIS_URL`, then run one scheduler/worker process from `backend/`:

  `celery -A celery_app:celery worker --beat --loglevel=INFO --concurrency=1`

  The daily task creates tomorrow's delivery schedule at 22:00 Asia/Kolkata. Monthly billing runs on the first day at 01:15 Asia/Kolkata for the prior month. Schedule/invoice uniqueness constraints make retries safe. Do not run multiple beat schedulers for the same environment. A web service alone does not execute these tasks. Confirm the worker is running and inspect its task logs before claiming automation is live.

The backend readiness endpoint checks MySQL connectivity, expected application tables, and (when Celery is enabled) the Redis broker. `/api/health/live` is process liveness only; `/api/health/ready` must return HTTP 200 with database/schema checks `ok` before the frontend is pointed at the API. A database that answers `SELECT 1` but has not been migrated now returns HTTP 503.

## Migrations

The initial revision `20261118_0001` is a **fresh, empty-database baseline**. It refuses to run if application tables already exist; it intentionally cannot downgrade because dropping the baseline could destroy data. Existing PostgreSQL databases or MySQL datasets are not converted by this revision.

For review only, after checking that `DATABASE_URL` points to the empty disposable database:

~~~powershell
cd backend
$env:APP_ENV = "staging"
# Set DATABASE_URL, JWT_SECRET_KEY, QR_SECRET and FRONTEND_ORIGIN privately first.
flask --app app db upgrade
python scripts/validate_mysql_schema.py
flask --app app db check
~~~

Do not run these commands against a live customer database until a separate backup, migration and recovery plan has been reviewed and approved. Existing data from any database engine requires an explicit export/import project; changing the URL is not data migration.

## Vercel frontend

Configure the existing project with root directory `frontend`, build command `npm run build`, and output `dist`. Set `VITE_API_URL` to the real Render API base ending in `/api`. Set `VITE_REVIEW_DEMO=true` only when pointing at the isolated seeded review service. All `VITE_*` variables are public browser values; never put database or service credentials there.

## Safe demo data

For an isolated review database only:

1. Apply the initial migration.
2. Set `ALLOW_DEMO_SEED=true` temporarily in the review service and run `python seed.py` from its backend root.
3. Set it back to false. The seed script refuses production, requires `DATABASE_URL` and `DEMO_DATABASE_URL` to match, and refuses a non-empty schema.
4. Enable reviewer login links in Vercel only for the review deployment.

The demo records are synthetic and shared/editable. Do not collect real personal, customer or payment data in the review environment.

## Backups and restore

Before entering real data, confirm the chosen database plan's backup and retention guarantees. Make periodic encrypted `mysqldump` exports stored outside the database provider, and perform a restore drill into a separate disposable MySQL-compatible database. Verify migration revision, row counts, key foreign-key relationships, and representative order, delivery, invoice and payment records. Record the tested recovery point and recovery duration. No backup or restore drill has been performed from this checkout.

## Release gates

Before sharing a live review deployment, verify all three roles, access isolation, orders, subscriptions, schedule generation, QR expiration/replay behavior, billing, inventory rollback, complaints, email (if enabled), and scheduled-job execution (if enabled). Check browser network errors and `/api/health/ready` against the actual service URLs. No provider URL or successful deployment is claimed by this document.

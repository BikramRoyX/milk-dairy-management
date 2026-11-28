# Milkroute Deployment Guide

**Official academic title:** Milk Dairy Management and Home Delivery System
**Application brand:** Milkroute

## Target architecture

- GitHub: source and CI.
- Vercel: React/Vite frontend.
- Render: Flask API.
- MySQL 8: synopsis database engine and CI target. A MySQL-protocol-compatible TiDB deployment is also supported, but it is TiDB rather than MySQL 8 itself. Confirm acceptability with the evaluator.
- Redis/Celery: optional scheduler and background worker; jobs remain inactive until a Redis broker and worker/beat process are provisioned.
- SMTP: optional outbound email; no SMTP account is configured by this repository.

## Verified state from this source copy

The attached Render log shows the app can connect to its database, but the readiness probe finds 23 application tables missing and returns HTTP 503 until Render times out. The production schema and real-user registration have not been verified. Configure connection values, CA certificates, and service credentials privately in provider dashboards.

## Production database

1. Create a dedicated production database in MySQL 8 or TiDB's **MySQL-compatible** mode. Do not populate it with synthetic demo accounts.
2. In TiDB, open **Connect** and copy the assigned host, port, username and database. Use port `4000` and include any account prefix exactly as shown by TiDB.
3. Use this SQLAlchemy URL shape in Render's private environment settings:

   `mysql+pymysql://USER:URL_ENCODED_PASSWORD@HOST:4000/DATABASE_NAME`

   URL-encode special characters in the username/password as required by SQLAlchemy. Do not paste the full URL into chat or commit it.
4. In TiDB IP Access Control, allow the Render service's outbound CIDR ranges. Find them in the Render service dashboard under **Connect → Outbound**; allowing only your computer's public IP will not allow Render. See [Render outbound IP addresses](https://render.com/docs/outbound-ip-addresses).
5. Enable TLS. Obtain the CA certificate from TiDB's connection instructions. Upload it to Render as a secret file and set `DB_SSL_CA` to the resulting absolute file path (not a local Windows path or the literal `<CA_PATH>`). Set `DB_SSL_ENABLED=true`.
6. Do not create application tables manually. Apply the checked-in migration only to a confirmed-empty database after reviewing the target connection. The initial baseline refuses to run on a database with existing application tables.

The TiDB connection details are private. Keep them in Render's environment/secrets, not Vercel, GitHub Actions logs, or source files.

## Render API

Create one production Render service from `render.yaml`, with `backend/` as the service root, `pip install -r requirements.txt` as the build command, and Gunicorn as the web start command. `backend/.python-version` pins the runtime to Python 3.11.11. The blueprint does not run database migrations automatically.

Required environment settings:

- `APP_ENV=production`.
- `DATABASE_URL` using `mysql+pymysql`.
- Independent random `JWT_SECRET_KEY` and `QR_SECRET` values, each at least 32 characters.
- `FRONTEND_ORIGIN` set to the exact HTTPS Vercel origin.
- `ADMIN_REGISTRATION_KEY` is optional; when configured, it must be a unique secret of at least 32 characters and is required for public admin self-registration. Store it only in Render's environment settings. Never use an unrestricted public admin signup without this key.
- `DB_SSL_ENABLED=true`; set `DB_SSL_CA` to the TiDB CA secret-file path.
- Pool settings sized to the database plan's connection limit.

Optional services:

- Email: configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, and `SMTP_FROM`, then set `EMAIL_NOTIFICATIONS_ENABLED=true`. Startup validation requires host and sender when email is enabled. Password reset links are sent through this SMTP connection; without SMTP, the API deliberately returns a generic message and does not issue a visible reset token. Test link delivery and one-time use with a controlled staging account before sharing the site.
- Scheduled work: configure `CELERY_ENABLED=true` and a private `REDIS_URL`, then run one scheduler/worker process from `backend/`:

  `celery -A celery_app:celery worker --beat --loglevel=INFO --concurrency=1`

  The daily task creates tomorrow's delivery schedule at 22:00 Asia/Kolkata. Monthly billing runs on the first day at 01:15 Asia/Kolkata for the prior month. Schedule/invoice uniqueness constraints make retries safe. Do not run multiple beat schedulers for the same environment. A web service alone does not execute these tasks. Confirm the worker is running and inspect its task logs before claiming automation is live.

The backend readiness endpoint checks MySQL connectivity, expected application tables and model columns, and (when Celery is enabled) the Redis broker. `/api/health/live` is process liveness only; `/api/health/ready` must return HTTP 200 with database/schema checks `ok` before the frontend is pointed at the API. A database that answers `SELECT 1` but is missing columns used by the current app returns HTTP 503.

## Migrations

The initial revision `20261118_0001` is a **fresh, empty-database baseline**. It refuses to run if application tables already exist; it intentionally cannot downgrade because dropping the baseline could destroy data. Existing PostgreSQL databases or MySQL datasets are not converted by this revision. Revisions `20261120_0002` and `20261121_0003` add product/order-delivery fields. Revision `20261127_0004` adds the nullable `users.business_name` field used by admin signup; run the normal `flask --app app db upgrade` step to apply it before using the updated API.

First validate migrations in a disposable staging database. For a new production database, only after confirming it contains no application tables and that Render's `DATABASE_URL` points to that database, open the service's **Shell** and run from its `backend/` root:

~~~sh
flask --app app db upgrade
flask --app app db current
flask --app app db check
~~~

The baseline creates the missing schema and refuses to run if application tables already exist; if the database is not empty, stop and plan a backed-up data migration instead. Do not point this command at a database containing existing customer data. Confirm `/api/health/ready` returns HTTP 200 with database and schema checks `ok`.

For an existing MySQL/TiDB database at `20261118_0001`, first back up and validate on a disposable copy. Revisions `20261120_0002` and `20261121_0003` add product image/description fields and link one-time order items to delivery records. Confirm the migration head and test existing data before deploying code that depends on these fields. The delivery revision adds constraints; it has not been verified against the live database in this checkout.

## Vercel frontend

Configure one Vercel production project with root directory `frontend`, build command `npm run build`, and output `dist`. Set `VITE_API_URL` to the production Render API base ending in `/api`, then redeploy. The login page has no shared demo credentials. All `VITE_*` variables are public browser values; never put database or service credentials there.

## User accounts

Customers create their own accounts through registration. Administrator self-registration requires the private `ADMIN_REGISTRATION_KEY` configured in Render; keep it out of the frontend and share it only with approved administrators. Delivery accounts are created by an administrator. Test registration and role access in a disposable staging environment before inviting real users. Do not seed synthetic accounts into production.

## Backups and restore

Before entering real data, confirm the chosen database plan's backup and retention guarantees. Make periodic encrypted `mysqldump` exports stored outside the database provider, and perform a restore drill into a separate disposable MySQL-compatible database. Verify migration revision, row counts, key foreign-key relationships, and representative order, delivery, invoice and payment records. Record the tested recovery point and recovery duration. No backup or restore drill has been performed from this checkout.

## Release gates

Before inviting real users, verify all three roles, access isolation, registration, orders, subscriptions, schedule generation, QR expiration/replay behavior, billing, inventory rollback, complaints, email (if enabled), and scheduled-job execution (if enabled) in staging. Check browser network errors and `/api/health/ready` against the production service. No provider URL or successful deployment is claimed by this document.

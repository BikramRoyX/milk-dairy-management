# MilkRoute Deployment Guide

This guide prepares the **Milk Dairy Management and Home Delivery System** for a Vercel frontend and a Render Flask API. It does not claim that any cloud resource exists. The deployment must go to staging first; production requires a separate explicit approval after staging verification.

## Current readiness and deployment blockers

- The repository has no Alembic/Flask-Migrate configuration or migration revisions. `backend/schema.sql` is a base schema, not a safe upgrade mechanism. Do not automatically execute it against an existing database. Create, review, and validate a baseline migration on a disposable MySQL 8 database before deployment that needs schema changes.
- The Render blueprint intentionally has no `preDeployCommand` for migrations. Apply only reviewed, backward-compatible migrations through a separately approved deployment procedure after backup and staging validation.
- A managed MySQL provider, staging URL, domains, credentials, uptime monitor, and error-monitoring project have not been selected/configured. See [STAGING_VERIFICATION.md](STAGING_VERIFICATION.md); staging E2E is not complete.
- Background jobs are disabled by default. Enabling them requires managed Redis and separately deployed Celery worker and singleton Celery Beat processes. Do not start multiple Beat schedulers.
- Invoices and QR images are generated on demand and returned from memory. The current code has no user upload workflow and does not depend on durable local file storage. If attachments are added later, use object storage with private access and signed download links; never rely on an ephemeral web-instance disk.

## Configuration files

- `backend/.env.development.example`: local development template.
- `backend/.env.test.example`: test-only secrets and database template.
- `backend/.env.production.example`: documentation template; do not copy into a deployment artifact or commit real values.
- `frontend/.env.example`: local Vite API URL. In Vite, `VITE_*` values are embedded in public browser assets; put only a public HTTPS API URL there, never credentials or signing secrets.
- `render.yaml`: Render Python web service blueprint. Add secret values in the Render dashboard, not YAML. Its `sync: false` variables are prompted/configured per environment.
- `frontend/vercel.json`: Vite static output and SPA route rewrite.

## Staging deployment sequence

1. Create a dedicated staging project/environment on each provider. Use a separate managed MySQL 8 database with TLS, least-privilege credentials and no production data. Add restricted network access where supported.
2. Establish and review the initial Alembic migration plan. Restore/seed only synthetic staging data. Never run the existing base schema over a non-empty database.
3. Create a Render Blueprint from `render.yaml`. Configure `DATABASE_URL` using the managed MySQL endpoint and URL-encode reserved password characters. Configure distinct, randomly generated `JWT_SECRET_KEY` and `QR_SECRET` values (at least 32 characters), and set `FRONTEND_ORIGIN` to the exact HTTPS staging frontend origin. Keep `CELERY_ENABLED=false` unless Redis, worker, Beat and monitoring have all been provisioned.
4. The app rejects production SQLite, weak/reused secrets, wildcard/local CORS and non-HTTPS frontend origins. `/api/health/live` checks process liveness; `/api/health/ready` checks MySQL and, when enabled, Redis plus a responsive Celery worker. The web service blueprint uses readiness as its health check.
5. Create a Vercel project rooted at `frontend/`, build with `npm run build`, output `dist`, and define `VITE_API_URL` as the exact staging API base URL ending in `/api`. Vite variables are public. Add that Vercel origin to the backend CORS allowlist via `FRONTEND_ORIGIN`.
6. Configure provider-managed HTTPS and attach custom domains only after DNS ownership verification. Update the frontend environment variable and backend CORS origin to the final HTTPS origins, redeploy, then test certificate validity and browser API calls. Do not use HTTP origins outside local development.
7. Deploy staging and record actual URLs and deployment IDs in [STAGING_VERIFICATION.md](STAGING_VERIFICATION.md). Run health/readiness checks, migrations on the disposable DB, and end-to-end cases for admin, customer and delivery executive. Verify role boundaries, recurring delivery idempotency, QR expiry/replay, invoice totals/payment records, rollback behavior and Asia/Kolkata scheduling. Do not create production accounts/data as test fixtures.
8. Only after staging passes, produce a reviewed production deployment plan and request explicit approval before applying it.

Render Blueprints support a checked-in YAML service definition and health check path; HTTP health checks can gate deployment traffic. Vercel configuration supports the static output directory and SPA rewrites. See [Render Blueprint reference](https://render.com/docs/blueprint-spec), [Render health checks](https://render.com/docs/health-checks), and [Vercel project configuration](https://vercel.com/docs/project-configuration/vercel-json).

## Secrets and environment separation

Use separate provider environments and independent secrets for development, tests, staging and production. Store production/staging values only in the provider's encrypted environment-variable manager. Rotate JWT/QR secrets with an explicit token invalidation/reverification plan. Restrict dashboard access and audit secret changes. Never put database credentials, Redis credentials, SMTP passwords, Sentry DSNs, JWT keys, or QR keys in frontend variables or source control.

Production requires a MySQL/MariaDB SQLAlchemy URL and a specific HTTPS frontend origin. Optional email requires SMTP host, port, user, password and sender configured server-side. Error reporting is wired through optional `SENTRY_DSN`; it sends no default PII and tracing is disabled. Create the Sentry project and alert rules separately, then verify with a controlled staging-only test exception before relying on it.

## Jobs, timezone and worker operations

Celery is disabled unless `CELERY_ENABLED=true`. If enabled, configure `REDIS_URL` to managed Redis with TLS/auth as provided by that service, deploy a Celery worker running `celery -A tasks.celery worker -l info`, and exactly one Celery Beat scheduler running `celery -A tasks.celery beat -l info`. The existing Celery timezone is `Asia/Kolkata`; scheduled tasks use the app's business-date helper. Confirm provider clocks are UTC, compare scheduled execution logs against Asia/Kolkata, and monitor failed/retried jobs. Readiness fails when Redis or the worker cannot be reached. Do not enable jobs until their retry/idempotency behavior is verified in staging.

## Persistent data, backups and restore

Database durability belongs to the selected managed MySQL service. Before go-live, enable provider automated backups and point-in-time recovery if offered; record actual retention, RPO/RTO, encryption, access owners, and billing tier in the operations runbook. Also keep periodic encrypted logical exports in a separate access-controlled storage account. Never store backup files in the API container filesystem or commit them.

Restore procedure:

1. Announce maintenance and stop writes/background workers for the affected environment.
2. Select a provider snapshot or encrypted logical backup and restore it to a **new isolated database**, not over the source. Obtain the endpoint and credentials from the provider secret manager.
3. For an uncompressed SQL export, restore with `mysql --host=<RESTORE_HOST> --user=<RESTORE_USER> --password --database=<RESTORE_DATABASE> < backup.sql`. For compressed exports, decompress through a secure stream or use the provider's documented import tool; do not place secrets in command history.
4. Validate schema/version, row counts, foreign-key consistency and representative customer/order/invoice/delivery records. Run application readiness and a read-only smoke test against the restored database.
5. Record snapshot/export ID, timestamps, operators and measured recovery time. Repoint staging first. Production recovery requires an approved incident change, tested rollback path and DNS/secret update plan.

No backup policy or restore has been executed yet because the database provider is not selected. Before release, run a restore drill and document observed RPO/RTO.

## Monitoring and operations

- Send application logs to provider log drains. Production Flask logs are JSON with timestamp, severity, logger and message; protect log access and retention. Do not log credentials, auth tokens, QR payloads or payment details.
- Configure Sentry using a project-specific `SENTRY_DSN` and alert on new/unhandled errors. Its SDK integration is optional and app startup fails clearly if a DSN is configured without the SDK.
- Configure an external uptime monitor for `GET /api/health/ready`, with a reasonable alert threshold and incident contact; use `/api/health/live` only for process-level monitoring. Add SSL expiry alerts for custom domains.
- Monitor MySQL availability/connections/storage, Redis availability/evictions when enabled, worker heartbeat/queue depth, failed scheduled tasks, HTTP 5xx/latency and backup completion. Provider alerts and an external uptime check are complementary.
- Deployment automation may build and deploy staging from the approved branch. Keep production deployment manual with an approval gate; never make schema migration a blind automatic deploy step.

## Rollback

For an application-only failure, roll back to the last healthy immutable deployment and verify readiness and role workflows. Database changes must use an expand/contract migration compatible with both app versions; prefer a forward fix when data transformations make downgrade unsafe. Do not automatically drop columns/tables or restore a backup over a live production DB. Record the change, backup reference and recovery decision.

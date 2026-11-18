# Live Deployment Gap Review

**Review date:** 2026-11-17  
**Status:** Not ready for live deployment. No Vercel, Render/Railway, managed database, Redis, staging, or production service has been deployed or verified.

This review describes remaining work by target service. Templates are preparatory configuration only; they do not create accounts, provision services, migrate data, or prove a deployment is healthy.

## Vercel frontend

| Item | Status | Required before live traffic |
|---|---|---|
| Vite build/output and SPA rewrite | Configured, build unverified | `frontend/vercel.json` sets build command, `dist`, and SPA fallback. `npm run build` failed locally because esbuild could not spawn (`EPERM`). Run `npm ci` and build on supported CI. |
| Vercel project and connected Git branch | Not configured | Create/select project with project root `frontend`; choose the reviewed working branch and enable preview deployments. |
| Public API base | Not configured | Set `VITE_API_URL` per Vercel environment to the actual HTTPS API base ending `/api`. It is public browser data; never put secrets there. |
| Custom domain and HTTPS | Not configured | Add the approved domain in Vercel, complete DNS verification, wait for managed TLS issuance, and verify certificate and SPA deep links. |
| Deployment verification | Not run | Check login, all three role route guards, API calls, error/empty states and desktop/mobile behavior against staging. |

## Flask API on Render or Railway

| Item | Status | Required before live traffic |
|---|---|---|
| Render service definition | Template added | `render.yaml` defines a Render web service. A service has not been created; blueprint validity/deployment has not been checked by Render. |
| Runtime / dependency install | Locally unverified | Install `backend/requirements.txt` in hosted build; ensure pinned Gunicorn/Sentry packages resolve and app starts. Backend pytest was blocked by missing `python-dotenv`. |
| Production variables | Not configured | Set `APP_ENV=production`, Supabase PostgreSQL `DATABASE_URL`, unique JWT/QR secrets (>=32 chars), exact HTTPS `FRONTEND_ORIGIN`, and desired optional SMTP/Sentry settings in the host secret manager. |
| Database connection pool/TLS | Not verified | Use Supabase direct or session-pooler connection as supported by Render; require TLS, least-privilege role, bounded pool settings and reviewed network policy. Never use SQLite in production. |
| Health checks | Code/config added, endpoint unverified | Host `/api/health/ready` must return 2xx after database connectivity is established; probe `/api/health/live` separately. |
| Logs/error alerts | Partially prepared | JSON app logs and optional Sentry integration exist. Configure provider retention/log access, create Sentry project/alerts and verify a controlled staging error arrives. |
| Service domain/HTTPS | Not configured | Add/verify approved custom domain and TLS at the selected host; verify HTTPS redirect and CORS from the final frontend origin. |

## Supabase PostgreSQL

| Item | Status | Required before live traffic |
|---|---|---|
| Provider/database | Not selected | Select Supabase, provision isolated staging and production projects, enable TLS, least-privilege credentials and suitable backup policy. |
| Schema/migrations | Implemented but unverified | Flask-Migrate/Alembic and a fresh-database PostgreSQL baseline are checked in. Run upgrade/downgrade and recovery checks against disposable PostgreSQL; never apply baseline to a non-empty database. |
| PostgreSQL validation | Not run | Run schema comparison, all backend tests, concurrency/idempotency checks against disposable PostgreSQL. Local validation is blocked by unavailable Python dependency installation and no PostgreSQL server/client. |
| Backup/PITR | Not configured | Enable provider backups/PITR; document actual retention, encryption, owners, RPO/RTO and alerting. |
| Restore drill | Not run | Restore a backup to an isolated new database, validate schema and representative synthetic records, time recovery, record evidence. Never overwrite a live DB during a drill. |

## Redis and scheduled jobs

| Item | Status | Required before enabling jobs |
|---|---|---|
| Redis | Optional, not configured | Provision managed Redis with TLS/auth and set `REDIS_URL` in server-side secrets. |
| Celery worker | Disabled | Set `CELERY_ENABLED=true` only after deploying/monitoring worker and Redis. Worker start intentionally fails when disabled. |
| Celery Beat | Not deployed | Run exactly one scheduler to avoid duplicate schedule triggers; confirm Asia/Kolkata schedule and UTC timestamps in logs. |
| Retry/idempotency and job checks | Not staged | Run subscription generation, billing, low-stock and missed-delivery jobs on staging; test repeat, concurrent execution and worker restart recovery. Readiness reports Redis/worker only when jobs are enabled. |

## Domains, security and monitoring

- Configure exact frontend origin in API CORS and exact public API base in Vercel. Verify preflight and authorized/unauthorized requests from the deployed browser origin.
- Use HTTPS for the frontend and API; verify certificates, domain ownership and renewal alerts.
- Add uptime monitoring for `/api/health/ready`, SSL expiration alerts, provider/database/Redis/worker alerts and incident contacts.
- Re-run dependency vulnerability scanning. Earlier available npm output reported 6 high and 1 moderate vulnerabilities; current advisory details are unknown.
- Resolve medium security findings in `KNOWN_ISSUES.md`, including password-reset throttling, enumeration behavior, vehicle input validation, and CSP/token exposure review.
- Execute authorization/IDOR, QR replay, duplicate billing/delivery, inventory concurrency, failure/rollback and all three role flows on staging.

## Release gate

Do not route production traffic until CI builds pass, dependency/security review is resolved, PostgreSQL migration and recovery are validated, staging E2E passes for all roles, health/alerts/backups/restore are verified, and a production release plan is reviewed. Production deployment requires the user's explicit approval. See [DEPLOYMENT.md](DEPLOYMENT.md), [STAGING_VERIFICATION.md](STAGING_VERIFICATION.md), and [FINAL_RELEASE_REPORT.md](FINAL_RELEASE_REPORT.md).

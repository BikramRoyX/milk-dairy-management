# Milkroute Known Issues

Status reviewed 2026-11-27. The dated observations below are retained as historical evidence; fresh public Render checks on this date returned HTTP 503 for both liveness and readiness. No deployment or test success is inferred from source changes.

| Severity | Issue | Required action |
|---|---|---|
| **High** | Backend tests pass on SQLite, but MySQL integration and concurrency tests remain skipped. | Configure a disposable local MySQL 8 database ending in `_test`; run the MySQL suite and migration checks before staging. |
| **High** | MySQL migration and transaction behavior have not run against MySQL 8 or TiDB. | Run the MySQL CI job and validate migration, constraints, rollback, concurrency, and data types against a disposable database. |
| **High** | The existing Alembic root revision was converted from PostgreSQL to MySQL in source. It only supports a new empty schema. | Never point it at an existing database. Existing PostgreSQL/MySQL data needs a backed-up, rehearsed export/import plan. |
| **High** | TiDB Cloud Starter is MySQL-protocol-compatible, but not the MySQL 8 product specified by the synopsis. | Confirm with the academic supervisor that TiDB is acceptable, or use a real MySQL 8 instance for deployment. |
| **High** | A prior readiness check found missing application tables; the latest public liveness and readiness requests return HTTP 503, so current DB/schema health is unknown. | Check Render service events/logs; apply only reviewed migrations to the intended database, then verify readiness before accepting real users. |
| **High** | Celery recurring tasks and SMTP notifications are code/configuration only. | Configure Redis and a single Celery worker/beat process; configure SMTP and verify delivery. They are disabled by default. |
| **High** | No end-to-end staging run, backup/restore drill, or current deployed-commit health check is verified. | Deploy the reviewed feature commit to isolated staging, test the three roles, and record backup/restore and health evidence. |
| **Medium** | Registration does not verify email ownership. | Add an expiring verification flow if public accounts will be used beyond a supervised review. |
| **High** | The deployed `main` login flow still asks users to paste a reset token, and SMTP is not verified. | Feature-branch fix sends a one-time reset link and keeps SMTP failures non-enumerating; merge/deploy it and test with configured SMTP. |
| **Medium** | JWT is stored in `sessionStorage`; no content security policy was verified. | Review browser token exposure and configure suitable security headers before real-user production use. |
| **Medium** | No browser-based E2E suite or frontend unit-test command is present. | Add and run UI tests for ADMIN, CUSTOMER, and DELIVERY workflows and responsive layouts. |
| **Medium** | Some large report/list endpoints may load unbounded rows or lazy relationships. | Profile realistic data, add pagination/eager loading, and verify query counts before scaling. |
| **Low** | Several admin actions use native `window.prompt`/`window.confirm`. | Replace with accessible in-app dialogs when UI polishing resumes. |

## Scope notes

- No user upload endpoint is present; upload validation is currently out of scope.
- Payment records represent manually received payments; no payment gateway is connected.
- The initial migration is for a brand-new empty MySQL database only. It is not a PostgreSQL-to-MySQL converter.
- Frontend `npm audit` currently reports zero vulnerabilities and the Vite production build passes locally; GitHub Actions must still validate the pushed lockfile on CI.
- The administrator registration flow requires the private `ADMIN_REGISTRATION_KEY`; the latest business-name field and migration have not yet been tested or confirmed deployed.

## Historical production verification — 2026-11-21

- **Verified live:** Vercel serves the landing page (HTTP 200); Render readiness reports database and schema `ok`; the configured Vercel origin passes the Render login-route CORS preflight.
- **Critical, live customer catalogue currently errors:** the latest read-only check returned HTTP 500 from `/api/products/`. Earlier, it returned HTTP 200 with an empty catalogue. The deployed code expects fields introduced by migrations `20261120_0002` and `20261121_0003`; the live migration revision was not inspected, so a schema mismatch is a likely cause, not confirmed. Check `flask --app app db current` against the intended database and apply migrations only after a backup/rehearsal. After the endpoint works, the dairy administrator must add verified product records; no fictional production products were inserted.
- **High, password reset depends on SMTP:** without a configured SMTP host and sender, requests intentionally return a generic message and no email can be delivered. The feature branch now sends a one-time link instead of asking users to paste a token; SMTP delivery must be configured and tested after deployment.
- **High, blocks full release verification:** four MySQL/TiDB integration tests were skipped because no disposable integration database URL was available. Do not substitute the live database.
- **High, blocks live fix:** at that time, the updated code was on feature branch `copilot/functional-dairyflow-app`; Render was configured to deploy `main`. Confirm the current branch/deployment status before relying on this historical note.
- **Medium, needs browser follow-up:** local Edge headless screenshots at the requested 320px output width showed clipped landing hero text. A final CSS adjustment was made after that capture, but a reliable post-adjustment mobile viewport check remains outstanding.

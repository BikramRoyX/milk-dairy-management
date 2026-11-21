# Milkroute Known Issues

Status updated 2026-11-19. These issues remain release-relevant; no deployment or test success is inferred from source changes.

| Severity | Issue | Required action |
|---|---|---|
| **High** | Backend tests pass on SQLite, but MySQL integration and concurrency tests remain skipped. | Configure a disposable local MySQL 8 database ending in `_test`; run the MySQL suite and migration checks before staging. |
| **High** | MySQL migration and transaction behavior have not run against MySQL 8 or TiDB. | Run the MySQL CI job and validate migration, constraints, rollback, concurrency, and data types against a disposable database. |
| **High** | The existing Alembic root revision was converted from PostgreSQL to MySQL in source. It only supports a new empty schema. | Never point it at an existing database. Existing PostgreSQL/MySQL data needs a backed-up, rehearsed export/import plan. |
| **High** | TiDB Cloud Starter is MySQL-protocol-compatible, but not the MySQL 8 product specified by the synopsis. | Confirm with the academic supervisor that TiDB is acceptable, or use a real MySQL 8 instance for deployment. |
| **High** | The Render database connects, but the latest readiness check found 23 missing application tables. | Confirm the production database is empty, run the initial Alembic migration once from Render Shell, then verify schema readiness before accepting real users. |
| **High** | Celery recurring tasks and SMTP notifications are code/configuration only. | Configure Redis and a single Celery worker/beat process; configure SMTP and verify delivery. They are disabled by default. |
| **High** | No end-to-end staging run, backup/restore drill, or current deployed-commit health check is verified. | Deploy the reviewed feature commit to isolated staging, test the three roles, and record backup/restore and health evidence. |
| **Medium** | Registration does not verify email ownership. | Add an expiring verification flow if public accounts will be used beyond a supervised review. |
| **Medium** | Password reset email failure can distinguish a known account from an unknown one when SMTP is enabled. | Normalize the public response while retaining internal delivery diagnostics. |
| **Medium** | JWT is stored in `sessionStorage`; no content security policy was verified. | Review browser token exposure and configure suitable security headers before real-user production use. |
| **Medium** | No browser-based E2E suite or frontend unit-test command is present. | Add and run UI tests for ADMIN, CUSTOMER, and DELIVERY workflows and responsive layouts. |
| **Medium** | Some large report/list endpoints may load unbounded rows or lazy relationships. | Profile realistic data, add pagination/eager loading, and verify query counts before scaling. |
| **Low** | Several admin actions use native `window.prompt`/`window.confirm`. | Replace with accessible in-app dialogs when UI polishing resumes. |

## Scope notes

- No user upload endpoint is present; upload validation is currently out of scope.
- Payment records represent manually received payments; no payment gateway is connected.
- The initial migration is for a brand-new empty MySQL database only. It is not a PostgreSQL-to-MySQL converter.
- Frontend `npm audit` currently reports zero vulnerabilities and the Vite production build passes locally; GitHub Actions must still validate the pushed lockfile on CI.

## Production verification recheck — 2026-11-21

- **Verified live:** Vercel serves the landing page (HTTP 200); Render readiness reports database and schema `ok`; the configured Vercel origin passes the Render login-route CORS preflight.
- **High, blocks customer review:** the live products endpoint currently returns an empty catalogue (`total: 0`). Add or import approved real catalogue records through the admin workflow before claiming the shopping journey is ready. No live records were added during verification.
- **High, blocks full release verification:** four MySQL/TiDB integration tests were skipped because no disposable integration database URL was available. Do not substitute the live database.
- **High, blocks deployment of local work:** this checkout is two commits behind `origin/copilot/functional-dairyflow-app` and has uncommitted changes. The current hosted service is on `main`; the local code has not been pushed/deployed.
- **Medium, needs browser follow-up:** local Edge headless screenshots at the requested 320px output width showed clipped landing hero text. A final CSS adjustment was made after that capture, but a reliable post-adjustment mobile viewport check remains outstanding.

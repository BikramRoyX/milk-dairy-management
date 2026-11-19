# Milkroute Known Issues

Status updated 2026-11-19. These issues remain release-relevant; no deployment or test success is inferred from source changes.

| Severity | Issue | Required action |
|---|---|---|
| **High** | Backend tests pass on SQLite, but MySQL integration and concurrency tests remain skipped. | Configure a disposable local MySQL 8 database ending in `_test`; run the MySQL suite and migration checks before staging. |
| **High** | MySQL migration and transaction behavior have not run against MySQL 8 or TiDB. | Run the MySQL CI job and validate migration, constraints, rollback, concurrency, and data types against a disposable database. |
| **High** | The existing Alembic root revision was converted from PostgreSQL to MySQL in source. It only supports a new empty schema. | Never point it at an existing database. Existing PostgreSQL/MySQL data needs a backed-up, rehearsed export/import plan. |
| **High** | TiDB Cloud Starter is MySQL-protocol-compatible, but not the MySQL 8 product specified by the synopsis. | Confirm with the academic supervisor that TiDB is acceptable, or use a real MySQL 8 instance for review. |
| **High** | Render and TiDB are not connected; no service URLs, database credentials, or CA certificate are configured here. | Add secrets privately in Render, run the migration on an empty review database, then verify readiness and the three role workflows. |
| **High** | The current npm audit result is not known for the Chart.js lockfile. A previous user-reported audit found 17 vulnerabilities, and this environment cannot reach the npm registry. | Run `npm.cmd ci`, `npm.cmd audit --offline=false`, and `npm.cmd run build` in a network-enabled environment/CI. Do not claim a clean audit until verified. |
| **High** | Celery recurring tasks and SMTP notifications are code/configuration only. | Configure Redis and a single Celery worker/beat process; configure SMTP and verify delivery. They are disabled by default. |
| **High** | No staging deployment, browser-based end-to-end run, backup/restore drill, or production health check is verified. | Deploy and test isolated staging first; record actual URLs, health responses, and restore evidence. |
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

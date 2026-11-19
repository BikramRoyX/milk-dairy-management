# Approved Synopsis Alignment

Official project title: **Milk Dairy Management and Home Delivery System**. Application brand: **Milkroute**.

## Changes made in this source copy

| Synopsis item | Update | Validation status |
|---|---|---|
| MySQL 8 | Switched the SQLAlchemy production configuration and Alembic empty-schema baseline to MySQL/PyMySQL. Added MySQL 8 CI configuration and retained SQLite for fast unit tests. | Local SQLite suite passes; MySQL 8 migration/integration still needs CI and disposable DB validation. TiDB runtime not independently verified. |
| Chart.js | Replaced Recharts components and dependencies with Chart.js 4 and `react-chartjs-2`; charts still consume live analytics API responses and preserve no-data states. | Frontend production build and dependency audit pass locally. |
| Redis/Celery scheduling | Added Celery worker/beat configuration and idempotent daily delivery and previous-month billing tasks, scheduled in Asia/Kolkata. Redis is an explicit opt-in; readiness checks Redis when enabled. | Source changed; no Redis broker/worker is configured in Render, so automatic jobs are not active yet. |
| Automated email | Existing SMTP notification delivery is retained. Added startup validation when email notifications are enabled and deployment settings/examples for SMTP. | Feature requires private SMTP credentials and a successful delivery test. No mail provider is configured here. |

## Database caveat

TiDB Cloud Starter is MySQL-protocol-compatible, not Oracle MySQL 8. The checked-in CI job targets actual MySQL 8. Connect the application to the TiDB review resource only after receiving its CA/connection values, applying the baseline to an empty dedicated database, and running schema/transaction tests against that service. If the synopsis is interpreted as requiring the exact MySQL 8 product, use an actual MySQL 8 server for the presentation/review.

## Migration safety

`20261118_0001` is only for a new empty database. It does not convert an existing PostgreSQL schema or import data. The old PostgreSQL audit/plan files are marked superseded. No live database has been changed by these local code edits.

## Remaining proof before claiming full alignment

1. Run SQLite unit tests, MySQL 8 migration/integration tests, and the frontend production build successfully.
2. Connect a disposable TiDB/MySQL-compatible review database and validate migrations, data types, constraints, SQL queries, row locks, transactions, and rollback behavior.
3. Configure and verify the scheduler worker and Redis broker; verify one daily schedule and one month-end billing cycle with retry/idempotency checks.
4. Configure SMTP privately and verify a real review-account email end-to-end.
5. Run staging workflows for ADMIN, CUSTOMER and DELIVERY roles and record actual deployment URLs/health results.

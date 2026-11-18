# MilkRoute PostgreSQL Migration Audit

**Audit date:** 2026-11-18  
**Repository:** `BikramRoyX/milk-dairy-management`  
**Branch / commit:** `copilot/functional-dairyflow-app` / `e6b3841338bac9ba674cd9224b316f3bc980b3f2`  
**Official academic title:** Milk Dairy Management and Home Delivery System

## Scope and method

This is a repository-only, read-only audit of the Flask/SQLAlchemy database path, schema and migration SQL, routes/services, database tests, environment examples, CI and Render configuration. No production or staging database was contacted. No migration or deployment was run. The working tree was clean at the start of the audit.

## Executive finding

The checked-out application is currently MySQL-first and is **not ready to connect to Supabase PostgreSQL**. No PostgreSQL driver is pinned, production config explicitly rejects PostgreSQL, test URL validation only accepts SQLite or local MySQL/MariaDB, and there is no Flask-Migrate/Alembic revision history. The checked-in SQL schema and one hand-written migration are MySQL-specific. A safe PostgreSQL baseline and conversion process must be established and tested on an isolated database before any hosted database is considered.

## Files and configuration inspected

- `backend/config.py`, `backend/app.py`, `backend/extensions.py`, `backend/requirements.txt`
- All SQLAlchemy models in `backend/models.py`
- `backend/schema.sql`, `backend/migrations/20261116_phase1_relational_changes.sql`, and migration/schema validation scripts
- Database-facing API routes, `backend/services/delivery.py`, `backend/services/inventory.py`, `backend/tasks.py`
- Backend test fixtures and test modules, including `test_mysql_integration.py`
- Backend environment examples, `.github/workflows/ci.yml`, `render.yaml`, deployment/testing documentation

## Git and verification state

- Branch: `copilot/functional-dairyflow-app`
- HEAD: `e6b3841338bac9ba674cd9224b316f3bc980b3f2` (`Fix backend CI test and schema validator imports`)
- Working tree: clean at audit start
- No production credentials or database endpoints were available or used.
- Tests were inspected, not run as part of this audit. There is no current successful PostgreSQL CI evidence in the checked-in workflow.

## Configuration and dependencies

`backend/config.py` takes `DATABASE_URL`, defaults development to SQLite, and validates production as MySQL/MariaDB only. `validate_test_database_url()` permits SQLite and local MySQL/MariaDB only. `backend/app.py` uses Flask-SQLAlchemy and checks readiness with portable `SELECT 1`; it does not configure PostgreSQL connection options or engine pool sizing. `backend/requirements.txt` pins `PyMySQL==1.1.1` but contains no PostgreSQL DBAPI driver, Flask-Migrate or Alembic.

Recommended target driver is Psycopg 3, pinned as `psycopg[binary]` for a straightforward Render Linux deployment, with SQLAlchemy URL form `postgresql+psycopg://...`. PostgreSQL tests should use the same driver and a disposable PostgreSQL instance. SQLite should remain a quick unit-test backend only, not the sole relational validation backend.

## Models, data types, constraints and indexes

The ORM uses portable SQLAlchemy types: integer primary/foreign keys, strings/text, booleans, dates, `Numeric` for prices/quantities, and `DateTime`. These map to PostgreSQL, but timestamp semantics require a deliberate correction: model timestamps are `DateTime` without timezone awareness, and application code stores UTC as naive values using `.replace(tzinfo=None)`. PostgreSQL `timestamp without time zone` can hold those values, but the convention is implicit and brittle. The migration should standardize UTC instant fields on `TIMESTAMP WITH TIME ZONE` (`DateTime(timezone=True)`) and use aware UTC values throughout, with a reviewed data conversion. Calendar values such as subscription/delivery service dates remain `DATE`.

`db.Enum(...)` is used for roles, plans, order/delivery/billing/complaint/notification/purchase/movement states. SQLAlchemy's PostgreSQL dialect can create native PostgreSQL enum types; that introduces separately named schema objects and needs explicit, reviewed create/alter/drop ordering in Alembic. Choose either stable, explicitly named PostgreSQL enum types or `VARCHAR` plus named `CHECK` constraints, then keep the choice consistent across migrations and models.

Existing integrity provisions include positive price/quantity and non-negative product stock checks; unique constraints for subscription/date deliveries, subscription skips, customer/month/year bills, and several idempotency keys; and indexes for role/status, assignments/date/status, user/order date, bill/payment status/date, notification unread state, inventory movement product/date and audit actor/date. These are good portable foundations. Schema audit should additionally compare every check, index, default and FK action; current MySQL validator omits some of these comparisons.

Foreign keys are generally represented portably. Some explicitly use `CASCADE` or `RESTRICT`; several others omit `ondelete`, which means the database default behavior applies. The PostgreSQL baseline must preserve reviewed referential actions and validate behavior, rather than infer all deletes from ORM relationship cascades. Avoid changing delete semantics as an incidental part of dialect migration.

## MySQL-specific and SQLite-specific findings

### MySQL-specific

- `backend/schema.sql`: `CREATE DATABASE ... CHARACTER SET`, `USE dairy`, `AUTO_INCREMENT`, inline MySQL `ENUM`, `ENGINE=InnoDB`, and MySQL index syntax.
- `backend/migrations/20261116_phase1_relational_changes.sql`: `USE dairy`, `AUTO_INCREMENT` and MySQL table/index DDL. It is not executable PostgreSQL migration SQL.
- Production and development database examples use `mysql+pymysql`; config has MySQL/MariaDB allowlists.
- CI provisions MySQL 8 and applies `schema.sql`; MySQL schema validation requires a local MySQL database called `dairy`.
- `test_mysql_integration.py` is MySQL-gated and will skip on SQLite/PostgreSQL; it needs to be refactored into dialect-neutral integration coverage or replaced with PostgreSQL-focused tests.

### SQLite-specific

- SQLite appears as the default local/test database (`sqlite:///dairy.db`, in-memory test fixture) and in config tests. No handwritten SQLite-only SQL such as `PRAGMA`, `rowid`, SQLite date functions or `INSERT OR REPLACE` was found in the inspected backend paths.
- SQLite differs in behavior despite ORM portability: `SELECT ... FOR UPDATE` is not a row-lock guarantee, SQLite type affinity does not enforce PostgreSQL/MySQL numeric precision in the same way, and SQLite does not enforce declared foreign keys unless `PRAGMA foreign_keys=ON` is enabled on each connection. No such SQLite connection hook was found. SQLAlchemy documentation confirms SQLite's FK declarations are inert by default without that pragma. [SQLAlchemy SQLite foreign-key guidance](https://docs.sqlalchemy.org/en/20/dialects/sqlite.html#foreign-key-support)
- Tests using SQLite therefore cannot establish the locking, FK, enum, decimal, or transaction behavior needed for PostgreSQL release confidence.

## Workflow compatibility review

### Subscription scheduling

The scheduler uses portable ORM queries, Python date/month calculations, `begin_nested()` savepoints, row locks only in selected paths, and a unique `(sub_id, scheduled_date)` guard. PostgreSQL supports these primitives. The idempotency constraint is the strongest concurrent duplicate guard. The existing concurrency tests only run when the dialect is MySQL, so PostgreSQL lock/isolation behavior is unverified. Schedule selection also performs per-executive delivery counts and can create N+1 query growth; that is a performance issue rather than a PostgreSQL syntax blocker.

### Monthly billing

Billing uses SQLAlchemy `extract('month'/'year', ...)`, date bounds and ordinary transactions/savepoints; these are PostgreSQL-compatible. The unique `(user_id, billing_month, billing_year)` constraint protects duplicate bills. Current `created_at` values are interpreted as UTC-naive before conversion to Asia/Kolkata; that assumption must be represented explicitly when moving timestamps to `timestamptz`. Add PostgreSQL tests for month boundaries, retries, duplicate generation and rollback.

### Inventory and order transactions

Inventory and order paths use `SELECT ... FOR UPDATE`, savepoints/transactions, numeric quantities, check constraints and ledger idempotency. PostgreSQL supports row-level locks and these constraints. SQLite tests do not exercise equivalent row locking. Ensure lock acquisition order remains consistent across order cancellation, inventory receipt/adjustment and delivery confirmation; test simultaneous updates and rollback under PostgreSQL. `StockMovement.idempotency_key` is nullable, so unique constraints do not stop multiple rows with null keys; decide whether this is intentional or make keys mandatory for events that need replay protection.

### QR verification and delivery

QR signatures are generated in Python HMAC code; PostgreSQL does not affect cryptographic verification. Verification selects the delivery `FOR UPDATE`, validates assignment, scheduled business date, expiry and signature, then deducts stock and records delivery in one transaction. PostgreSQL supports the row lock and transaction model. Expiry/confirmation fields currently use naive UTC datetimes, so convert them consistently to timezone-aware UTC. Add concurrent verification/replay tests against PostgreSQL to prove a QR cannot cause duplicate stock deduction or delivery confirmation.

## Schema and migration drift

There is no `migrations/versions` Alembic history, no `alembic.ini`, no Flask-Migrate dependency or CLI setup. The only checked-in SQL migration is an unversioned MySQL patch that creates legacy `invoice_items`, `payments`, `password_resets` and a different `stock_movements` shape. Current models instead define `bill_line_items`, `payment_transactions`, `password_reset_tokens`, and a `stock_movements` table with `quantity_delta`, `stock_after`, movement type and idempotency fields. The patch also says to run manually against an existing `dairy` database. It must **not** be applied to production or used as the PostgreSQL baseline.

`backend/schema.sql` is a MySQL base schema, not an upgrade mechanism. Its names broadly follow the current ORM but it must be compared against metadata before baseline generation; hand-maintained DDL, old patch files and model evolution need reconciliation first. The current validator only supports MySQL and validates a subset of metadata.

## Supabase pooling and SSL

For a persistent Render Flask service, use Supabase direct PostgreSQL connectivity if Render can reach the endpoint's IP family. If Render's outbound path is IPv4-only, Supabase documents shared session pooler mode as the persistent-connection alternative. Use the actual Supabase Dashboard connection string; pooled username/host details are provider-generated. Supabase's transaction pooler is designed for short-lived/serverless workloads and has session-state limitations; it does not support prepared statements in shared transaction mode. Do not select that mode without driver-specific prepared-statement configuration and integration testing. [Supabase connection modes](https://supabase.com/docs/guides/database/connecting-to-postgres)

Require encrypted connections (`sslmode=require` at minimum); for certificate identity verification, configure the provider CA and `verify-full` where supported. Supabase notes that `require` encrypts but does not verify the server certificate. Keep one backend-only URL in Render secrets; never put it in `VITE_*` values. Use a least-privileged application database role, small SQLAlchemy connection pools appropriate to Render worker/thread counts, `pool_pre_ping`, finite connection timeout, and a direct migration connection when operationally available. [Supabase SSL guidance](https://supabase.com/docs/guides/platform/ssl-enforcement)

## Audit conclusion

**Not ready for Phase 2 execution against hosted data.** The next safe step is implementation on an isolated disposable PostgreSQL database: make config/driver support PostgreSQL, define the Alembic baseline after ORM/schema reconciliation, then validate migrations and business transaction behavior with PostgreSQL CI. Production DB access and deployment remain out of scope until the owner separately approves a reviewed staging and migration plan.

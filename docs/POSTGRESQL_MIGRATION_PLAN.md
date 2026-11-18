# MilkRoute PostgreSQL Migration Plan

**Status:** Proposed plan only. No database connection, migration, data copy or deployment has been performed.  
**Target:** Flask/SQLAlchemy on Render using Supabase PostgreSQL; React/Vite on Vercel.  
**Official academic title:** Milk Dairy Management and Home Delivery System

## Guardrails

- Work on `copilot/functional-dairyflow-app`; do not merge to `main` without approval.
- Do not access or mutate production while implementing and testing this plan.
- Use a dedicated disposable PostgreSQL database for development/CI and a separate Supabase staging project for staging validation.
- Preserve existing MySQL support or data until the migration decision and source-data inventory are approved. Do not assume the repository's MySQL schema is the live database.
- Never apply the hand-written MySQL migration or a fresh baseline to a non-empty database.
- Keep all database URLs/passwords in local ignored environment files or provider secret stores. Never expose them to Vite/browser code.
- Deploy schema changes only through reviewed, reproducible migration files.

## Phase A — Establish PostgreSQL support locally

1. Pin Psycopg 3 (`psycopg[binary]`) and use SQLAlchemy URL `postgresql+psycopg://...`.
2. Update production database URL validation to accept the supported PostgreSQL dialect and reject SQLite for production. Update test URL validation to allow only the test dialects and explicit isolated PostgreSQL hosts/databases; keep a hard guard against production URLs.
3. Add explicit SQLAlchemy engine/pool configuration: modest `pool_size` and `max_overflow` aligned to Render worker/thread count and Supabase limits, `pool_pre_ping`, and finite connection timeout. Support the chosen TLS options without logging credentials.
4. Use a timezone-aware UTC convention: model instant columns become `DateTime(timezone=True)` and writes/comparisons use aware UTC datetimes. Keep service dates as `DATE`. Define and test a conversion for any existing naive values, treating them as UTC only where source behavior proves that assumption.
5. Decide how enum fields are represented. Prefer stable explicit type names if using PostgreSQL native enums, or use strings with named checks. Avoid anonymous per-column enum type names and ensure Alembic can safely evolve values.

## Phase B — Reconcile metadata, base schema and legacy SQL

1. Compare all ORM metadata against `backend/schema.sql` and the legacy database shape if one exists. Record table/column/constraint/index differences in a reviewed mapping.
2. Treat `backend/migrations/20261116_phase1_relational_changes.sql` as a legacy, MySQL-only artifact. Do not translate it line-for-line: its invoice/payment/password-reset/stock tables do not match the current ORM. Determine whether it was ever applied anywhere and inventory any records in those legacy tables before defining a conversion.
3. Decide whether existing MySQL data must migrate. If yes, prepare an export-and-import mapping for each real source table, including enums, decimals, booleans, timestamps, IDs, foreign keys and tables not represented by current models. If no existing records need retention, document that fact and create a clean baseline only in a new empty target database.
4. Set a SQLAlchemy naming convention for constraints/indexes before generating the first migration so future revisions and rollbacks have stable names.

## Phase C — Create and validate migration history

1. Add Flask-Migrate/Alembic configuration and versioned revisions under the backend migration directory. Select one canonical migration source; do not maintain competing Alembic and Supabase SQL histories for the same schema.
2. Generate the initial PostgreSQL baseline from reconciled model metadata, then manually review all DDL, including PostgreSQL enum create/drop ordering, identities, constraints, index definitions and defaults. Autogeneration is a proposal and must not be accepted blindly.
3. Apply the complete migration chain to a fresh disposable PostgreSQL database. Confirm empty-to-current upgrade, schema reflection, and documented downgrade or forward-recovery behavior. Because destructive downgrade can lose data, define where rollback is safe and where recovery requires restoring a backup or applying a forward fix.
4. Add migration checks to CI: clean PostgreSQL service, apply all revisions, compare DB schema with model metadata, and exercise a representative migration recovery path on disposable data. Keep SQLite tests for fast unit coverage but not as proof of PostgreSQL behavior.

## Phase D — PostgreSQL workflow verification

Run integration tests against PostgreSQL for:

- **Subscriptions/deliveries:** daily, weekly and month-end schedule rules; pause/skip/end date; duplicate concurrent generation; unique `(sub_id, scheduled_date)` guard; transaction rollback.
- **Billing/payments:** business-month UTC bounds; duplicate concurrent invoice generation; partial/full balance updates; idempotent payment retries; duplicate payment uniqueness and rollback.
- **Inventory/orders:** stock row locks; concurrent deductions and receipts; no negative stock; ledger consistency; duplicate order replay; cancellation reversal; failure rollback across order and stock ledger.
- **QR deliveries:** assigned-executive authorization; not-yet-due and expiry cases; concurrent/replayed QR verification; one delivery confirmation and one stock deduction only; failure atomicity.
- **Schema semantics:** enum values, FK actions, unique/null behavior, numeric precision/rounding, timezone-aware storage, case-insensitive search, pagination, and indexes used by large-list queries.

Replace or generalize tests whose names/conditions hard-code MySQL. Preserve a separate MySQL regression job only if ongoing MySQL support is an explicit requirement; otherwise PostgreSQL is the required relational integration job and SQLite remains unit-only.

## Phase E — Supabase and Render staging connection

1. Create a **separate staging Supabase project** with synthetic data only. Do not point the Render staging service at a production project.
2. Select a connection mode based on actual Render networking: Supabase direct for a compatible persistent service, or shared session pooler if needed for IPv4. Do not copy or invent endpoint details; copy the actual URL from Supabase Connect. Use transaction pooling only if tests validate the driver/session behavior.
3. Require TLS. At minimum set `sslmode=require`; where feasible use `verify-full` with Supabase's CA certificate. Supabase notes that `require` encrypts but does not authenticate the server certificate. Use an application role with only required schema/table permissions, not dashboard owner credentials.
4. Configure Render `DATABASE_URL` as a secret/environment variable and tune SQLAlchemy pool sizes against the selected plan's connection limits and the service's worker/thread count. Use a separate protected migration URL if the app role lacks DDL permissions; never expose it to frontend clients.
5. Apply migrations only to staging after backup/recovery plan review. Verify readiness and actual transaction workflows. Record the real staging service URLs and results; do not claim staging success before observing it.

## Phase F — Data migration if an existing MySQL database must be retained

1. Identify and authorize the exact source database and owner. Determine database size, table counts, downtime tolerance, write-freeze window and retention policy. The current repository audit cannot establish whether such a source exists.
2. Take a restorable source backup and test its restore into an isolated clone. Preserve the original source unchanged.
3. Apply the PostgreSQL schema to a clean target. Import in dependency order with explicit transformations. Preserve IDs and reset PostgreSQL identity sequences above the maximum imported values.
4. Compare per-table row counts, key ranges, null counts, totals, financial balances, stock ledger reconciliations, delivery state counts and sampled row values. Verify all foreign keys and uniqueness constraints.
5. Test application reads/writes and end-to-end role flows on the isolated target. If a cutover is later approved, define a write freeze or carefully designed change-capture/catch-up plan; do not dual-write casually.
6. Keep source backup and rollback instructions. Do not delete or alter the source as part of this project phase.

## Phase gates and evidence

Phase 2 may begin only after review/approval of this audit. PostgreSQL implementation is not complete until the driver/configuration, migration baseline, isolated PostgreSQL CI, business workflow tests and recovery strategy are implemented and the actual checks pass. Staging is not production. Production migration or deployment requires a separate explicit approval and a reviewed database-specific change plan.

## References

- [Supabase: connect to PostgreSQL](https://supabase.com/docs/guides/database/connecting-to-postgres)
- [Supabase: SSL enforcement](https://supabase.com/docs/guides/platform/ssl-enforcement)
- [Supabase: deploy database migrations](https://supabase.com/docs/guides/deployment/database-migrations)
- [SQLAlchemy: PostgreSQL dialect and Psycopg](https://docs.sqlalchemy.org/en/20/dialects/postgresql.html)
- [Alembic: autogenerate limitations](https://alembic.sqlalchemy.org/en/latest/autogenerate.html)

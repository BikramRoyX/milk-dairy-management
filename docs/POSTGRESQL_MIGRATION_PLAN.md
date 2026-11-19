# PostgreSQL Migration Plan

> **Superseded:** This plan targeted Supabase PostgreSQL and is not the active database plan. The approved synopsis requires MySQL 8. See `SYNOPSIS_ALIGNMENT.md` and `DEPLOYMENT.md` for the current MySQL/TiDB-compatible plan.

## Scope and safety

The deployment target is Supabase PostgreSQL. Use a new, isolated Supabase project for review and a separate project for production. Never test destructive operations on production. Existing MySQL records are not automatically migrated.

## Implemented code/configuration path

1. Use psycopg 3 and normalize Supabase URL schemes to postgresql+psycopg.
2. Require PostgreSQL and TLS in staging/production; use finite SQLAlchemy connection pool settings and disable psycopg prepare statements for transaction-pooler compatibility.
3. Give PostgreSQL enum types distinct names.
4. Use Flask-Migrate/Alembic and a guarded initial baseline that refuses non-empty application schemas.
5. Preserve explicit unique constraints, foreign keys, checks, and indexes from SQLAlchemy metadata.
6. Use SQLite for fast isolated unit tests and local PostgreSQL databases ending in _test for integration tests.
7. Run disposable PostgreSQL migration, schema validation, and full backend tests in GitHub Actions.
8. Keep the Render start command free of automatic migrations. Apply reviewed migrations manually to a new/staging database before accepting traffic.
9. Keep demo seed data restricted to an isolated staging database and explicit opt-in.

## Existing data

The baseline does not import MySQL data and cannot safely be reused over an existing schema. If existing real data needs to move, first produce a read-only inventory and backup, map MySQL ENUM/date/decimal values to PostgreSQL, rehearse export/import into a disposable Supabase project, compare row counts and relationships, and test application workflows. Production cutover requires a separately reviewed plan and explicit approval.

## Validation required before Phase 2 sign-off

- Run Flask-Migrate upgrade and model-drift checks against the GitHub Actions PostgreSQL service.
- Run schema checks for all model tables, columns, indexes, unique/check constraints, and foreign keys.
- Run model round-trip, negative-stock constraint, transaction rollback, duplicate delivery generation, and duplicate payment replay tests.
- Inspect CI output for migration warnings or skipped/failing tests.
- This local source snapshot cannot execute PostgreSQL validation because PostgreSQL and Docker are absent; the CI workflow has not been run from this extracted archive.

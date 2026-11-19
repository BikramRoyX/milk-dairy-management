# PostgreSQL Migration Audit

> **Superseded:** This was written for the earlier Supabase PostgreSQL plan. The currently approved synopsis requires MySQL 8. The active implementation target is now MySQL 8, with TiDB Cloud Starter considered only as a MySQL-compatible college review service. See `SYNOPSIS_ALIGNMENT.md` and `DEPLOYMENT.md`.

**Scope:** The source tree available for this review, an extracted archive with no .git directory.
**Target:** Supabase PostgreSQL on Render.

## Initial repository findings

- backend/config.py accepted MySQL/MariaDB as production and defaulted to SQLite for development.
- backend/requirements.txt used PyMySQL; no PostgreSQL driver or Flask-Migrate dependency was present.
- SQLAlchemy models were mostly portable, but Enum columns did not have distinct names for PostgreSQL's schema-level enum types.
- The MySQL-only backend/schema.sql uses AUTO_INCREMENT and MySQL ENUM declarations. It is not a PostgreSQL migration.
- No Alembic environment or revision history was present in this source copy.
- The billing route used SQLAlchemy extract() without importing it.
- Concurrency logic uses SQLAlchemy transactions, row locks, uniqueness constraints, and savepoints; these need PostgreSQL execution to verify.
- Existing MySQL integration tests and schema validator target the previous database and are not part of the new CI path.
- No local PostgreSQL server, psql client, Docker, Supabase URL, or live deployment credential was available.
- Supabase transaction-pooler compatibility requires TLS and disabling prepared statements. The psycopg config reflects these requirements.

## Type, constraint, and query review

Models use integer keys, strings/text, booleans, Decimal/Numeric amounts, dates, timestamps, check constraints, unique constraints, foreign keys, and indexes, all supported by PostgreSQL. Explicitly named application enums avoid collisions among different status fields. ORM filters, LIKE/ILIKE, SQLAlchemy extract, SELECT FOR UPDATE, nested transactions, and savepoints are PostgreSQL-compatible in SQLAlchemy.

The previous MySQL schema file remains a legacy artifact; it is not executed by the PostgreSQL deployment or CI workflow.

## Validation limits

No PostgreSQL migration or integration test has run in this environment. The checked-in GitHub Actions PostgreSQL service is the required validation route after the code is placed in the connected Git repository. Do not claim compatibility is verified until that workflow passes.

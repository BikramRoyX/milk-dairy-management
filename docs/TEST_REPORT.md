# Milkroute Test Report

**Run date:** 2026-11-19
**Checkout:** `C:\Users\QC1-Pc\milk-dairy-management`
**Branch:** `copilot/functional-dairyflow-app`

## Verification results

| Check | Result | Evidence |
|---|---|---|
| Python syntax | PASS | Compiled backend Python sources with `py_compile`. |
| Alembic migration graph | PASS (static only) | `python backend/scripts/validate_migrations.py` reports one root, `20261118_0001`. No database migration was executed. |
| Backend SQLite suite | PASS | `backend\.venv\Scripts\python.exe -m pytest tests -q -p no:cacheprovider`: **83 passed, 4 skipped**. |
| MySQL 8/TiDB integration | NOT RUN (4 skipped) | Integration cases require a disposable local MySQL database; no test DB was configured. No production database was contacted. |
| Frontend clean install | PASS | `npm.cmd ci --foreground-scripts --cache .npm-cache`: 131 packages installed. |
| Frontend dependency audit | PASS | `npm.cmd audit --cache .npm-cache`: **0 vulnerabilities**. |
| Frontend production build | PASS | `npm.cmd run build` on Vite 8.3.8; output has separate chart and QR chunks, all below 500 kB. |
| Render/TiDB live check | Owner-reported only | Owner shared a prior readiness JSON with database `ok`. It predates the schema-readiness change and checks connectivity only; current deployed code/schema not verified here. |
| Vercel browser workflow | NOT RUN | No independent browser E2E against the deployed API was completed. |
| GitHub Actions | NOT VERIFIED | Current source branch is available locally; Actions results for the resulting commit are not yet available. |

## Changes validated in this pass

- The readiness endpoint checks both database connectivity and expected application tables; a reachable but unmigrated database now returns HTTP 503. Tests cover healthy and missing-schema cases.
- Frontend dependencies were updated to audited versions, the lockfile was regenerated, and Vite 8 code splitting separates charts and QR scanning.
- The MySQL validator on this branch already restricts integration inspection to safe local `_test` databases.

## Remaining release evidence

1. Run the GitHub Actions workflow on the final feature-branch commit, including MySQL 8 migration/schema tests.
2. Validate the migration on a disposable MySQL 8 database and separately on the TiDB review resource; do not target production.
3. Verify schema tables and the new readiness response on the deployed review service after pushing/deploying this change.
4. Run browser workflows for Admin, Customer, and Delivery against synthetic review data.
5. Rotate the TiDB password and Render deploy hook exposed earlier, then document backup/restore evidence.

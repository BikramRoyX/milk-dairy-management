# Milkroute Test Report

**Run date:** 2026-11-21
**Checkout:** `C:\Users\QC1-Pc\milk-dairy-management`
**Branch:** `copilot/functional-dairyflow-app`

## Verification results

| Check | Result | Evidence |
|---|---|---|
| Python syntax | PASS | Compiled backend Python sources with `py_compile`. |
| Alembic migration graph | PASS (static only) | `python scripts/validate_migrations.py` reports three revisions with root `20261118_0001`; no database migration was executed. |
| Backend SQLite suite | PASS | Latest full run: **92 passed, 4 skipped**. |
| MySQL 8/TiDB integration | NOT RUN (4 skipped) | Integration cases require a disposable local MySQL database; no test DB was configured. No production database was contacted. |
| Frontend clean install | PASS | `npm.cmd ci --foreground-scripts --cache .npm-cache`: 131 packages installed. |
| Frontend dependency audit | PASS | `npm.cmd audit --cache .npm-cache`: **0 vulnerabilities**. |
| Frontend production build | PASS | `npm.cmd run build` on Vite 8.3.8; output has separate chart and QR chunks, all below 500 kB. |
| Render/TiDB live check | Partial / live error | Read-only check: readiness reported database/schema `ok`, but public `/api/products/` later returned HTTP 500. Current deployed Alembic revision was not inspected. |
| Vercel browser workflow | NOT RUN | No independent browser E2E against the deployed API was completed. |
| GitHub Actions | NOT VERIFIED | The feature-branch push triggers hosted checks; successful completion has not been verified. |

## Changes validated in this pass

- The readiness endpoint checks database connectivity and model columns as well as tables; isolated tests cover a missing required product column.
- Frontend dependencies were updated to audited versions, the lockfile was regenerated, and Vite 8 code splitting separates charts and QR scanning.
- The MySQL validator on this branch already restricts integration inspection to safe local `_test` databases.

## Remaining release evidence

1. Run the GitHub Actions workflow on the final feature-branch commit, including MySQL 8 migration/schema tests.
2. Validate the migration on a disposable MySQL 8 database and separately on the TiDB review resource; do not target production.
3. Verify schema tables and the new readiness response on the deployed review service after pushing/deploying this change.
4. Run browser workflows for Admin, Customer, and Delivery against synthetic review data.
5. Rotate the TiDB password and Render deploy hook exposed earlier, then document backup/restore evidence.

## Follow-up — product error and password reset

- A later read-only request to the live Render `/api/products/` endpoint returned HTTP 500 with `{"error":"Internal server error"}`. The current application model expects product description/image columns and order-delivery linkage introduced by migrations `20261120_0002` and `20261121_0003`. A schema mismatch is plausible but not confirmed because the live migration revision was not queried. The new readiness check detects missing model columns; run it after a safe migration and deploy.
- Password reset now sends a one-time frontend link with the token in the URL fragment; the UI does not ask the user to paste a token. Email sending still requires SMTP settings, which were not verified on Render. The reset-link path and SMTP-failure response have backend tests.
- Sidebar scrollbar chrome is hidden while the navigation remains scrollable on short screens.
- Latest checks on the updated source: 92 backend tests passed, 4 MySQL tests skipped; Vite production build passed; migration graph validation passed; `pip check` and Python compilation passed. No production database write or deployment was performed.

## Follow-up — administrator business profile

The administrator registration flow now collects a business name and service area, stores the business name on `users`, returns it at login, and displays both details on Admin Overview. Migration `20261127_0004` adds the nullable column for existing databases. Focused API tests cover persistence, role login, and invalid business-name input; these additions have not been run in this environment. Apply the migration only after the updated backend code is deployed and the target database is confirmed.

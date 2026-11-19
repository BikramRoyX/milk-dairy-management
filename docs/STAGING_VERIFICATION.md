# Staging Verification Report

**Status: PARTIALLY CONFIGURED; end-to-end staging is not signed off.**
**Report date:** 2026-11-19

## Owner-reported environment

- Frontend: `https://milk-dairy-management-xi.vercel.app/`.
- API: `https://milk-dairy-management-72ik.onrender.com`.
- TiDB Cloud Starter MySQL-compatible staging database; schema and real-user workflows are not verified.
- Owner previously received a ready response reporting database `ok`. This result predates the current schema-aware readiness route and does not verify application tables.

## Verification matrix

| Check | Result | Evidence |
|---|---|---|
| Backend SQLite tests | PASS | **83 passed, 4 skipped** in the local feature checkout. |
| Frontend install/audit/build | PASS locally | `npm ci` passed; `npm audit` reports 0 vulnerabilities; Vite 8 build passed. |
| Migration graph | PASS (static) | One MySQL root revision, `20261118_0001`; no database migration executed. |
| MySQL 8 integration | NOT RUN | Four integration tests were skipped because there is no disposable MySQL test database configured. |
| TiDB schema and transactions | NOT VERIFIED | No migration or schema/transaction run against the review resource from this checkout. |
| Vercel-to-Render API/CORS | NOT VERIFIED | URLs and variable settings are owner supplied; no fresh browser API workflow was performed. |
| Current deployed commit/readiness | NOT VERIFIED | Push/deploy and provider commit SHA are not confirmed. |
| Role E2E, backups, jobs, SMTP | NOT RUN | Requires deployed isolated staging and configured service credentials. |

## Required staging proof

1. Push and deploy the reviewed feature-branch commit; record GitHub, Render, and Vercel commit IDs.
2. Apply `20261118_0001` only to a confirmed empty staging database; verify application tables and the Alembic revision.
3. Confirm `/api/health/ready` returns HTTP 200 with both database and schema checks `ok` after migration.
4. Confirm Vercel `VITE_API_URL` and Render CORS, test customer self-registration, and verify Admin and Delivery roles with accounts provisioned by an authorized administrator.
5. Rotate previously exposed credentials and record a database backup/restore rehearsal.

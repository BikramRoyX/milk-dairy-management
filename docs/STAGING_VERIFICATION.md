# Staging Verification Report

**Status: NOT DEPLOYED — no Render/TiDB/Vercel connection verified.**
**Report date:** 2026-11-19

The owner supplied `https://milk-dairy-management-xi.vercel.app/`, but this execution did not verify the site or its backend API. No production or staging database was contacted.

| Check | Result | Evidence / blocker |
|---|---|---|
| Git branch | Inspected | `copilot/functional-dairyflow-app`; local edits are pending a validated push. |
| Render API deployment | Not run | No Render API URL or dashboard access was available. |
| TiDB/MySQL connection | Not run | No private `DATABASE_URL` or TiDB CA certificate was present. |
| MySQL migration | Static graph passed; DB migration not run | Revision `20261118_0001` is a guarded empty-schema baseline. It has not run against a disposable MySQL 8/TiDB resource. |
| Backend tests | SQLite pass; MySQL not run | Using the user-created `.venv`: **81 passed, 4 skipped**. Skips are MySQL integration tests; no local MySQL/TiDB test database is configured. |
| Frontend install/build | Blocked locally | `npm ci` failed writing to the Windows npm cache (`EPERM`); a workspace-cache retry did not complete and was interrupted. `node_modules` is currently absent. Vite also fails to spawn esbuild (`EPERM`). |
| Git push | Blocked | `git add -A` cannot create `.git/index.lock` from this Codex process; direct remote access has no available GitHub credential. |
| Celery/Redis automation | Not configured | `CELERY_ENABLED=false`; no Redis URL or worker was provided. |
| SMTP email | Not configured | Email is disabled; no SMTP settings were supplied. |
| Vercel/API end-to-end workflows | Not run | No confirmed API URL or reviewer staging environment. |

## Required before staging sign-off

1. Push the reviewed feature branch and require GitHub Actions MySQL 8 and frontend build jobs to pass.
2. Add TiDB host, user, password, database and CA certificate to Render's private settings; use only a new empty review database.
3. Apply revision `20261118_0001`, check `/api/health/ready`, seed only synthetic demo records, then verify all three roles.
4. Configure a Redis broker/worker and SMTP provider only if enabling those workflows; test actual jobs and email.
5. Record provider deployment URLs, deployment IDs, health results, and end-to-end test evidence. Do not substitute examples for live evidence.

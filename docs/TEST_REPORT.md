# Milkroute Test Report

**Run date:** 2026-11-19
**Checkout:** `C:\Users\QC1-Pc\milk-dairy-management`
**Branch:** `copilot/functional-dairyflow-app`

## Results for this execution

| Check | Result | Evidence |
|---|---|---|
| Python syntax | **PASS (syntax only)** | `py_compile` compiled 48 backend Python files. This does not import dependencies or exercise application behavior. |
| Migration graph | **PASS (static)** | `python backend/scripts/validate_migrations.py` reported one root, `20261118_0001`. |
| Backend pytest (SQLite) | **PASS** | `backend\.venv\Scripts\python.exe -m pytest tests -q -p no:cacheprovider`: **81 passed, 4 skipped**. |
| MySQL/TiDB integration | **NOT RUN (4 SKIPPED)** | The four skipped cases require `TEST_DATABASE_URL` pointing to local disposable MySQL 8. No local server/Docker or test URL/CA was available. No live database was contacted. |
| Frontend dependencies | **BLOCKED** | Latest `npm.cmd ci --offline=false` failed writing to the user npm cache with `EPERM`; retry with a workspace cache hung and was interrupted. This checkout's `node_modules` is now absent. |
| Frontend production build | **BLOCKED LOCALLY** | `npm.cmd run build` fails because Vite/esbuild cannot spawn a child process (`spawn EPERM`). |
| `git diff --check` | **PASS** | Final rerun after whitespace cleanup exited 0. Git emitted only expected LF-to-CRLF warnings. |
| GitHub push | **BLOCKED** | `git add -A` is denied writing `.git/index.lock`; direct `git ls-remote` also lacks GitHub credentials (`SEC_E_NO_CREDENTIALS`). No commit or push occurred. |
| Render/TiDB deployment | **NOT CONNECTED** | No Render integration, TiDB host, URL, or CA secret configured. No deployment or migration was run. |
| Vercel preview | **NOT VERIFIED** | The supplied URL was inaccessible to the available web verifier. |

## Implementation state

The backend test defects found by the first test run were corrected, including product field duplication, billing date filtering, password-reset status/configuration, and safe QR test fixtures. Source targets MySQL through PyMySQL, with TiDB documented as a MySQL-protocol-compatible review option. The guarded baseline `20261118_0001` only supports an empty schema. The frontend uses Chart.js, and Celery jobs plus SMTP integration remain disabled until configured. These changes are not a live deployment and do not migrate existing data.

## Release gates

Before using a public review URL, push the feature branch from a normal PowerShell session, require GitHub Actions to pass, connect only a new disposable TiDB/MySQL database in Render, apply the empty-schema baseline, and verify readiness plus all three role workflows. Configure a separate Redis/Celery worker and SMTP only if enabling those requirements. Do not point the fresh baseline at any existing database.

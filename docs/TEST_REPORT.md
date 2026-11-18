# MilkRoute Test Report

## PostgreSQL Phase 2 validation addendum — 2026-11-18

This addendum records the Phase 2 implementation checks. It supersedes none of the historical 2026-11-17 results below.

| Check | Result | Evidence |
|---|---|---|
| Python syntax compilation | **PASS** | `python -m py_compile` succeeded for the changed application, migration, validator, and test modules. This does not execute imports or database behavior. |
| Git whitespace validation | **PASS** | `git diff --check` completed without whitespace errors. |
| Backend pytest | **BLOCKED — 0 tests collected** | `python -m pytest -q` failed while loading `tests/conftest.py`: `ModuleNotFoundError: No module named 'dotenv'`. |
| Alembic history validation | **BLOCKED** | `python scripts/validate_migrations.py` could not import Alembic: `ModuleNotFoundError: No module named 'alembic'`. |
| Dependency installation | **BLOCKED** | Installing `requirements.txt` could not write pip temporary wheel metadata because Windows returned `Permission denied`; the dependencies were not installed. |
| PostgreSQL migration, schema and integration tests | **NOT RUN** | No local PostgreSQL server/client or container runtime is available; port 5432 is not accepting connections. No remote or production database was contacted. |
| CI workflow | **NOT RUN** | The updated GitHub Actions workflow is present locally but was not pushed or executed. |

The PostgreSQL integration tests and migration baseline are therefore implemented but **not validated**. Run them only after installing dependencies and provisioning a disposable PostgreSQL 16 database; do not point the validation command at Supabase production data.

## Environment setup follow-up — 2026-11-18

| Check | Result | Evidence |
|---|---|---|
| Python runtime | **PASS (runtime found)** | `python --version` reports Python 3.13.14. Compatibility of the complete pinned dependency set remains unverified. |
| Isolated environment bootstrap | **BLOCKED** | A project-local venv was created, but the Windows Store Python `ensurepip` step could not write its bundled pip wheel into a temporary directory (`PermissionError: [Errno 13]`). The incomplete venv created for this attempt was removed. |
| Dependency installation retry | **BLOCKED** | Retried with temporary paths in both the approved workspace and user temp directory; pip could not write extracted wheel metadata in generated temporary subdirectories. The temporary-directory ACL issue persists. |
| Host environment `pip check` | **PASS, not project validation** | The global interpreter reports “No broken requirements found,” but required app packages such as `python-dotenv` and Alembic are absent, so this does not validate the project requirements. |
| Temporary-file cleanup | **PARTIALLY BLOCKED** | `backend/.pip-tmp/ensurepip-run/` was created for this retry. Removal was attempted only at that verified path; Windows denied access to pip-created child directories. Existing pip scratch directories were not recursively removed. |

**Phase 2.1 status: BLOCKED.** Dependency setup must be retried in a Python environment whose temporary directory permits wheel extraction, or after the temp-directory ACL issue is corrected. PostgreSQL-dependent validation remains blocked as recorded above.

## College review UI and demo preparation — 2026-11-18

| Check | Result | Evidence |
|---|---|---|
| Landing page implementation | **IMPLEMENTED, NOT BUILD-VERIFIED** | `/` now renders the public Milkroute landing page. The product showcase requests the public products API and has loading, empty, and unavailable states. No browser execution was available. |
| Registration CTA | **IMPLEMENTED, NOT RUNTIME-VERIFIED** | Landing-page CTAs link to `/login?mode=register`; the login page initializes its existing registration form from that query parameter. Backend tests could not run because dependencies are missing. |
| Responsive behavior | **IMPLEMENTED, NOT BROWSER-VERIFIED** | Responsive CSS and a keyboard-operable mobile menu were added. No viewport/browser checks were run. |
| Demo seed safety | **SYNTAX PASS; DATABASE NOT RUN** | `python -m py_compile backend/seed.py` passed. The script now requires explicit `ALLOW_DEMO_SEED=true`, refuses `APP_ENV=production`, and requires an existing migrated schema. It was not executed against a database. |
| College review guide | **CREATED** | `docs/COLLEGE_PROJECT_REVIEW_GUIDE.md` documents architecture, workflows, a timed walkthrough, known limitations, screenshot checklist, and viva questions. It does not claim a deployment or include fabricated screenshots. |
| Frontend install/build | **BLOCKED** | `npm ci` and `npm run build` both failed because `npm` is not recognized; `frontend/node_modules` is absent. Node is available, but Vite, esbuild, and JSX parsers are not installed. |
| Diff validation | **PASS** | `git diff --check` exited 0. Git printed expected LF-to-CRLF conversion warnings for edited files. |

The landing page and review guide are present, but UI behavior, frontend build, seeded demo workflows, and live deployment remain unverified.

## Environment and application validation continuation — 2026-11-18

| Check | Result | Evidence |
|---|---|---|
| Git | **PASS** | Git 2.56.1 is available. Working branch is `copilot/functional-dairyflow-app`; repository HEAD is `e6b3841338bac9ba674cd9224b316f3bc980b3f2`. Existing edits remain uncommitted. |
| Node.js | **PASS (runtime only)** | `node --version` reports `v24.22.3`. This executable is under the Codex bundled runtime's `dependencies/node/bin`; it is not a system Node.js installation and does not include npm. |
| npm and frontend packages | **BLOCKED** | `npm`/`npm.cmd` are not found, and `frontend/node_modules` is absent. `npm ci` and `npm run build` both fail immediately because PowerShell cannot resolve `npm`. No software was installed. |
| Python | **PASS (runtime found)** | `python --version` reports Python 3.13.14. The repository's documented local target is Python 3.11; a matching Python 3.11 interpreter is not on PATH. |
| Global `pip check` | **PASS, limited** | `python -m pip check` reports “No broken requirements found.” This checks the global interpreter only; the project requirements are not installed there. |
| Backend pytest | **BLOCKED — 0 tests collected** | `python -m pytest -q` fails while importing `backend/tests/conftest.py` because `python-dotenv` is missing. |
| Migration validator | **BLOCKED** | `python scripts/validate_migrations.py` fails because Alembic is not installed. |
| Python compilation | **PASS (syntax only)** | `python -m py_compile` passed for the changed backend, seed, migration, validator, and PostgreSQL test modules. It does not import dependencies or exercise the database. |
| PostgreSQL / Docker | **UNAVAILABLE** | `psql`, `postgres`, `initdb`, `pg_ctl`, Docker, and Podman are not found. `127.0.0.1:5432` does not accept connections. No remote database was contacted. |
| Frontend browser checks | **NOT RUN** | No npm installation, dev server, browser E2E runner, or deployed review URL is available in this environment. |
| Frontend manifest/import check | **PASS (limited static check)** | Node parsed `package.json`, `package-lock.json`, and `vercel.json`, and checked relative imports in 8 JS/JSX files. This is not a JSX parse, React test, or Vite build. |
| Public inventory response | **FIXED; REGRESSION TEST NOT EXECUTED** | Public product list/detail responses now omit exact `stock_qty` and `reorder_level`; admin responses retain them. Added assertions in `backend/tests/test_api.py`. Also corrected stale tests to the paginated catalog and bill-detail API shapes. Pytest remains blocked at `python-dotenv` import. |
| Deployment configuration | **STATIC REVIEW ONLY** | `frontend/vercel.json` specifies `npm run build`, `dist`, and an SPA rewrite. `render.yaml` specifies the `backend` root, pip install, Gunicorn, and `/api/health/ready`. Provider credentials, database, service URLs, and deployment runs were not available or verified. |

**Current release result: NOT READY.** Install a supported Node.js 24 Windows MSI (which provides npm), then run `npm ci` and `npm run build`. Resolve the Windows Python temporary-directory write restriction and install backend requirements in an isolated Python 3.11 environment. For PostgreSQL, use a local disposable PostgreSQL 16 instance or Docker only after it is installed and running; then run the Alembic upgrade/schema checks and PostgreSQL integration tests. Do not use production Supabase data for validation.

**Review date:** 2026-11-17  
**Overall result:** **Release verification incomplete**  
**Production-ready:** **No**

## Executed checks

| Check | Result | Evidence |
|---|---|---|
| Python syntax compilation | **PASS** | `python -c` compiled 40 backend Python files. This checks syntax only; it does not import the app or execute tests. |
| Frontend static parse | **PASS** | Node with the installed Babel parser parsed 7 JS/JSX source files, checked local imports, and parsed the CSS with PostCSS. |
| Migration-history validator | **PASS (limited)** | `python backend/scripts/validate_migrations.py` printed: “No Alembic revisions exist in this repository; the MySQL base schema is validated separately.” This confirms the lack of migrations; it does not validate rollback or a live schema. |
| Backend pytest | **BLOCKED — 0 tests collected** | From `backend`, `python -m pytest tests -q` failed importing `backend/tests/conftest.py`: `ModuleNotFoundError: No module named 'dotenv'`. |
| Python dependency installation | **BLOCKED** | `pip install -r backend/requirements.txt` could not write temporary wheel metadata (`Permission denied`). No workaround was used to fake or skip the dependency. |
| MySQL schema validator | **BLOCKED** | `python backend/scripts/validate_mysql_schema.py` failed at import with `ModuleNotFoundError: No module named 'sqlalchemy'`. `TEST_DATABASE_URL` is unset, no `mysql` client is available, and `127.0.0.1:3306` did not accept a connection. |
| Vite production build | **FAIL / environment-blocked** | `node node_modules/vite/bin/vite.js build` failed while Vite loaded `vite.config.js`: esbuild child process spawn returned `EPERM`. `npm` is not available in this shell, so `npm run build` could not be invoked. |
| Frontend automated test command | **NOT CONFIGURED** | `frontend/package.json` has only `dev`, `build`, and `preview` scripts. No unit/component test script or test runner is configured. |
| Browser E2E | **NOT RUN / NOT IMPLEMENTED** | `frontend/E2E_SCENARIOS.md` contains manual role scenarios, but there is no Playwright/Cypress configuration, browser spec, or automation dependency. No browser workflow was executed. |
| Desktop/mobile browser checks | **NOT RUN** | No runnable frontend build and no configured browser test runner were available. |
| MySQL integration/concurrency tests | **NOT RUN** | MySQL-only tests exist in `backend/tests/test_mysql_integration.py`, but no disposable local MySQL instance was available and pytest could not import the app. |
| npm dependency audit | **NOT RUN in this review** | `npm` is not on PATH. The last available install output from an earlier phase reported 7 vulnerabilities (1 moderate, 6 high), but this review did not obtain current advisory details. |
| GitHub Actions CI | **NOT VERIFIED** | `.github/workflows/ci.yml` is present, but this extracted workspace has no `.git` metadata or remote run information. No workflow result was available to inspect. |
| Secret scan | **LIMITED PASS** | A source-text regex scan found no credential-like assignment patterns in the scanned source. This is not a history scan and does not replace Gitleaks/TruffleHog or provider-side secret checks. |
| IDOR, SQL injection, XSS, and CSRF runtime checks | **NOT RUN** | Owner/role checks and ORM parameterization were reviewed statically. No adversarial request suite or browser security test could execute in this environment. |

## Existing test coverage reviewed (not executed)

The backend suite includes tests for password hashing, login limits, JWT logout/reset invalidation, role denial, address and notification ownership, order/payment/restock idempotency, QR replay, stock rollback/retry, subscription date handling, reports, and optional MySQL concurrency. The authored tests are not evidence of passing workflows until pytest runs successfully.

The three-role manual scenarios are described in `frontend/E2E_SCENARIOS.md`. They still need browser automation and execution against a disposable API/database for ADMIN, CUSTOMER, and DELIVERY accounts.

## Required verification before release

1. Install the pinned backend dependencies in a supported environment and run the full SQLite suite without suppressing failures.
2. Run the MySQL 8 schema comparison and all MySQL integration/concurrency tests against a disposable database.
3. Resolve the Vite/esbuild `EPERM` environment issue, then run `npm ci`, `npm audit`, and `npm run build`.
4. Add and run browser-based E2E coverage for all three roles, including IDOR, token expiry, invalid inputs, duplicate submissions, and failure recovery.
5. Validate the migration/recovery process and test desktop/mobile layouts and production bundle size.


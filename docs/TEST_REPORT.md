# MilkRoute Test Report

## Frontend audit and build follow-up — 2026-11-18

| Check | Result | Evidence |
|---|---|---|
| User PowerShell frontend build | **PASS (user-reported)** | Vite 6.4.6 built 2,096 modules. Outputs included `WorkspacePage` 69.53 kB, main JS 174.27 kB, QR scanner 375.25 kB, and charts 578.10 kB. The charts chunk still exceeds Vite's 500 kB warning threshold. |
| Full npm audit | **FAIL — 11 high** | Reproduced with `npm.cmd audit --offline=false --cache .npm-cache`. The findings trace to Picomatch through Vite 6.4.6 and Tailwind CSS 3.4.17 build tooling. npm proposes Vite 6.2.7 and Tailwind 4.3.5; these changes were not forced because they downgrade Vite outside the declared range and upgrade Tailwind across a major version. |
| Picomatch advisory status | **UNRESOLVED upstream** | GitHub Advisory GHSA-fc5q-39xc-vjpf lists affected Picomatch versions through 4.0.7 and currently lists no patched version. See [GitHub Advisory](https://github.com/advisories/GHSA-fc5q-39xc-vjpf). |
| Production dependency audit | **PASS — 0 reported** | After moving the build-only `@vitejs/plugin-react` package from `dependencies` to `devDependencies`, `npm.cmd audit --omit=dev --offline=false --cache .npm-cache --json` reported zero. The full development audit remains high. |
| Lockfile install | **PARTIAL / environment issue** | `npm ci` failed twice with Windows `ENOTEMPTY` while replacing existing `node_modules` folders. `npm install --include=dev --ignore-scripts --offline=false --cache .npm-cache` later completed and restored 199 packages; this is not equivalent to a successful clean `npm ci`. |
| Build after package classification change | **BLOCKED in Codex shell** | `npm run build` failed loading Vite config because esbuild child-process spawn returned `EPERM`. The earlier successful build was run in the user's normal PowerShell before the build-plugin dependency classification changed. |
| npm audit cache behavior | **NOTE** | This environment has npm `offline=true` by default; an audit without `--offline=false` returned 0 because it lacked current advisory data. The reported audit result above was obtained with online audit explicitly enabled. |

The production-only audit is clear, but a high-severity development-toolchain advisory remains. Treat the overall dependency audit as a release blocker until the packages are patched or the toolchain is replaced and the full audit and build pass.

## Reviewer demo-access changes — 2026-11-18

| Check | Result | Evidence |
|---|---|---|
| Demo/auth/backend Python syntax | **PASS (syntax only)** | `python -m py_compile` passed for `backend/seed.py`, `backend/app.py`, `backend/config.py`, `backend/routes/auth.py`, `backend/tests/test_demo_seed.py`, and `backend/tests/test_api.py`. No imports or DB writes were exercised. |
| Demo-seed and registration tests | **BLOCKED — 0 tests collected** | `python -m pytest tests/test_demo_seed.py tests/test_api.py -q` from `backend` exits 4 before collection because `python-dotenv` is missing. |
| Login-page JSX syntax | **PASS (static parse only)** | `@babel/parser` parsed `frontend/src/pages/LoginPage.jsx` with the JSX plugin. This does not verify rendering or form behavior. |
| Frontend build after review panel changes | **BLOCKED in Codex shell** | From `frontend`, `npm.cmd run build` fails when esbuild spawns with `EPERM`. The prior user-reported build predates this review panel. |
| Render demo blueprint and seed | **PREPARED, NOT DEPLOYED/RUN** | `render.demo.yaml` and the safer seeded demo workflow are present; no Render/Supabase instance has been created or modified. |
| Public site / demo credentials | **NOT VERIFIED** | Owner supplied `https://milk-dairy-management-xi.vercel.app/`; no API health, CORS, login, or database-backed workflow was verified at that URL. |

## Current checkout rerun — 2026-11-18

| Check | Result | Evidence |
|---|---|---|
| Backend Python compilation | **PASS (syntax only)** | `python -m compileall -q backend` exited 0. It printed warnings while scanning existing pip scratch directories; no application syntax error was reported. |
| Backend pytest | **BLOCKED — 0 tests collected** | `python -m pytest tests -q` from `backend` exits 4 because `python-dotenv` is missing while importing `app.py`. |
| Public registration throttling | **IMPLEMENTED; TEST NOT RUN** | Added a five-attempt-per-IP default, `Retry-After`, hashed address buckets, Postgres transaction locking, and a registration limit test. Pytest cannot collect due the missing `python-dotenv` dependency. |
| First-admin bootstrap | **SYNTAX PASS; DATABASE NOT RUN** | `backend/scripts/bootstrap_admin.py` compiles. It requires the migrated PostgreSQL service, production configuration, explicit interactive confirmation, and no existing admin. No account was created. |
| Alembic history validator | **BLOCKED** | `python scripts/validate_migrations.py` from `backend` exits 1 because Alembic is not installed. |
| Diff whitespace check | **PASS** | `git diff --check` exited 0; Git only reported LF-to-CRLF conversion notices. |
| Git branch/state | **INSPECTED** | Branch is `copilot/functional-dairyflow-app`; HEAD is `45056c3`. Current work is uncommitted. |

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
| Git | **PASS** | Git 2.56.1 is available. Working branch is `copilot/functional-dairyflow-app`; the user-reported clean/pushed HEAD is `45056c3` (`phase-2: add PostgreSQL validation and review updates`). This report was edited after that clean-status check and is currently uncommitted. |
| Node.js and npm | **PASS (user-installed)** | User PowerShell output reports Node `v26.13.1` and `npm.cmd` `11.20.0` from `C:\Users\QC1-Pc\Tools\nodejs`. Calling `npm` selects `npm.ps1`, which PowerShell blocks under the current execution policy; `npm.cmd` works without changing that policy. The repository documents Node 24 as its target, so CI should remain the compatibility check for that runtime. |
| Frontend dependency installation | **PASS (user-reported)** | User PowerShell output: `npm.cmd ci` added 194 packages and audited 195; npm reported 17 vulnerabilities (1 moderate, 16 high) and a deprecated Recharts 2.x branch. No dependency upgrade was applied. |
| npm audit | **CONFLICTING RESULTS** | A follow-up `npm.cmd audit` in the Codex shell returned 0 vulnerabilities (JSON summary also total 0). This conflicts with the user-reported 17 from `npm ci`; rerun `npm.cmd audit` in the same PowerShell environment and inspect before changing dependencies. |
| Python | **PASS (runtime found)** | `python --version` reports Python 3.13.14. The repository's documented local target is Python 3.11; a matching Python 3.11 interpreter is not on PATH. |
| Global `pip check` | **PASS, limited** | `python -m pip check` reports “No broken requirements found.” This checks the global interpreter only; the project requirements are not installed there. |
| Backend pytest | **BLOCKED — 0 tests collected** | `python -m pytest -q` fails while importing `backend/tests/conftest.py` because `python-dotenv` is missing. |
| Migration validator | **BLOCKED** | `python scripts/validate_migrations.py` fails because Alembic is not installed. |
| Python compilation | **PASS (syntax only)** | `python -m py_compile` passed for the changed backend, seed, migration, validator, and PostgreSQL test modules. It does not import dependencies or exercise the database. |
| PostgreSQL / Docker | **UNAVAILABLE** | `psql`, `postgres`, `initdb`, `pg_ctl`, Docker, and Podman are not found. `127.0.0.1:5432` does not accept connections. No remote database was contacted. |
| Frontend production build | **BLOCKED IN CODEX SHELL** | `npm.cmd run build` reaches Vite but fails while esbuild starts its service process: `Error: spawn EPERM`. This environment restriction prevents the build check; it is not a successful build. Rerun from normal PowerShell using `npm.cmd run build`. |
| Frontend browser checks | **NOT RUN** | No successful build/dev server, browser E2E runner, or deployed review URL is available in this environment. |
| Frontend manifest/import check | **PASS (limited static check)** | Node parsed `package.json`, `package-lock.json`, and `vercel.json`, and checked relative imports in 8 JS/JSX files. This is not a JSX parse, React test, or Vite build. |
| Public inventory response | **FIXED; REGRESSION TEST NOT EXECUTED** | Public product list/detail responses now omit exact `stock_qty` and `reorder_level`; admin responses retain them. Added assertions in `backend/tests/test_api.py`. Also corrected stale tests to the paginated catalog and bill-detail API shapes. Pytest remains blocked at `python-dotenv` import. |
| Deployment configuration | **STATIC REVIEW ONLY** | `frontend/vercel.json` specifies `npm run build`, `dist`, and an SPA rewrite. `render.yaml` specifies the `backend` root, pip install, Gunicorn, and `/api/health/ready`. Provider credentials, database, service URLs, and deployment runs were not available or verified. |

**Current release result: NOT READY.** In the user's normal PowerShell, run `npm.cmd run build` from `frontend` and rerun `npm.cmd audit` to reconcile the vulnerability count. Resolve the Windows Python temporary-directory write restriction and install backend requirements in an isolated Python 3.11 environment. For PostgreSQL, use a local disposable PostgreSQL 16 instance or Docker only after it is installed and running; then run the Alembic upgrade/schema checks and PostgreSQL integration tests. Do not use production Supabase data for validation.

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


## Current clone validation — 2026-11-18 (latest run)

| Check | Result | Evidence |
|---|---|---|
| Python syntax, changed backend files | **PASS** | `python -m py_compile backend/app.py backend/config.py backend/tasks.py backend/routes/deliveries.py backend/tests/test_delivery_schedule_endpoint.py backend/tests/test_config.py` exited 0. |
| Frontend source parse | **PASS (static only)** | Babel parsed `WorkspacePage.jsx`, `App.jsx`, `api.js`; PostCSS parsed `style.css`. |
| Git whitespace check | **PASS** | `git diff --check` exited 0; Git reported line-ending conversion notices. |
| Backend pytest | **BLOCKED — 0 tests collected** | `python -m pytest -q` fails importing `app.py`: `ModuleNotFoundError: No module named 'dotenv'`. |
| Migration graph check | **BLOCKED** | `python scripts/validate_migrations.py` fails: `ModuleNotFoundError: No module named 'alembic'`. |
| Vite production build | **BLOCKED in this Codex process** | `npm.cmd run build` fails loading Vite config because esbuild child process creation returns `spawn EPERM`. |
| PostgreSQL integration / migrations | **NOT RUN** | No disposable PostgreSQL service is available to this environment. |
| GitHub Actions / provider deployment | **NOT RUN** | Changes are uncommitted; no workflow run or provider URL was verified. |

The current edits remove the MySQL CI service and runtime dependencies for Redis/Celery/Sentry, and add the admin delivery schedule endpoint/UI plus endpoint tests. These changes have not yet been exercised by pytest or a production build.

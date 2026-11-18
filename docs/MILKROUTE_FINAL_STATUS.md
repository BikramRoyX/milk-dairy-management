# Milkroute Current Project Status

**Status:** NOT READY FOR VERIFIED LIVE COLLEGE REVIEW  
**Review date:** 2026-11-18  
**Working branch:** `copilot/functional-dairyflow-app`  
**Repository HEAD before this report update:** `45056c3` (`phase-2: add PostgreSQL validation and review updates`)

This is a status report for the current checkout, not a claim that a deployment or database has been verified. The report changes made during this execution are uncommitted.

## Implemented in the current project

- React/Vite frontend and Flask REST API structure.
- Customer registration/login, JWT session handling, role workspaces, and backend authorization code.
- Customer, product, order, subscription, delivery/QR, inventory, billing/payment record, complaints, reports, notifications, and supplier routes/workspaces.
- Public Milkroute landing page. It fetches the public catalog API and has loading, empty, and unavailable states.
- Public product responses no longer expose exact stock/reorder quantities; admin product responses retain inventory details. Regression assertions were added, but they remain unexecuted because backend test collection is blocked.
- Vercel SPA/build configuration and Render backend blueprint.
- PostgreSQL configuration, Alembic baseline, schema validator, and PostgreSQL integration tests have been added locally; database execution has not been validated.
- Demo seed script now requires explicit `ALLOW_DEMO_SEED=true`, rejects `APP_ENV=production`, expects an already migrated schema, and does not create tables.
- Public customer registration and password-reset request endpoints now have a database-backed IP throttle (default five requests per 15 minutes); tests are authored but not run because backend dependency installation is blocked.
- A private, interactive first-admin bootstrap command is available at `backend/scripts/bootstrap_admin.py`; it is not a public endpoint and has not been run against any database.
- Reviewer demo mode is prepared: `render.demo.yaml`, explicit `DEMO_DATABASE_URL` seed checks, a synthetic multi-module dataset, shared login helpers behind `VITE_REVIEW_DEMO=true`, and README credentials. This is for a dedicated editable sandbox only; it has not been deployed or PostgreSQL-tested.
- College presentation procedure and viva material in [COLLEGE_PROJECT_REVIEW_GUIDE.md](COLLEGE_PROJECT_REVIEW_GUIDE.md).

## Verification status

| Area | Status | Evidence |
|---|---|---|
| Python syntax | **PASS (limited)** | `py_compile` passed changed Python modules; this does not import dependencies or execute business logic. |
| Diff whitespace | **PASS** | `git diff --check` exited 0. |
| Backend tests | **BLOCKED** | Pytest collects zero tests because `python-dotenv` is absent. |
| Backend requirements / migrations | **BLOCKED** | Windows denied pip wheel writes to temporary directories; Alembic is absent. |
| PostgreSQL | **NOT VALIDATED** | No local PostgreSQL tools/server or Docker/Podman; localhost port 5432 is closed. No remote database was contacted. |
| Frontend dependency install | **MIXED** | User's earlier `npm.cmd ci` succeeded. After `@vitejs/plugin-react` was moved into `devDependencies`, two `npm ci` attempts here failed with `ENOTEMPTY`; `npm install --include=dev --ignore-scripts` restored 199 packages. Re-run clean install in normal PowerShell. |
| npm audit | **FULL AUDIT FAILS; PROD-ONLY PASS** | Online audit (`--offline=false`) reports 11 high development-toolchain findings through Picomatch/Vite/Tailwind. `npm audit --omit=dev --offline=false` reports zero after the React Vite plugin was reclassified as build-only. GitHub currently lists no patched Picomatch version. |
| Frontend build | **PASS USER-REPORTED; NOT RE-VERIFIED AFTER PACKAGE CHANGE** | User's Vite 6.4.6 build transformed 2,096 modules. Charts chunk remains 578.10 kB and emits Vite's >500 kB warning. Our sandbox build attempt fails at esbuild spawn with `EPERM`; no fresh success is claimed after the plugin dependency change. |
| Browser/UI workflows | **NOT RUN** | No frontend build/dev server, browser test runner, or verified staging URL is available. Responsive CSS and React routes are implemented but not browser-verified. |
| Live deployment | **NOT DEPLOYED / NOT VERIFIED** | Vercel and Render configuration exists, but no provider project, credentials, deployment URL, or deployment result is confirmed. Supabase connectivity is not tested. |

See [TEST_REPORT.md](TEST_REPORT.md) for exact command results and [KNOWN_ISSUES.md](KNOWN_ISSUES.md) for release gaps.

## Deployment configuration reviewed

- `frontend/vercel.json`: `npm run build`, `dist`, and SPA route rewrite.
- `render.yaml`: backend root directory, dependency install, Gunicorn start command, and `/api/health/ready` health check.
- Environment examples keep database credentials and signing secrets server-side. A real API URL, exact production CORS origin, and Supabase URL still need to be configured in the provider dashboards.

These files are configuration only. They do not prove that Vercel, Render, or Supabase services exist or are healthy.

## Manual steps needed next

1. In normal PowerShell, from the frontend directory, run:

   ```powershell
   npm.cmd ci
   npm.cmd audit --offline=false
   npm.cmd audit --omit=dev --offline=false
   npm.cmd run build
   ```

   The `--offline=false` flag is needed because npm is configured offline in the Codex shell; the offline audit falsely returned zero without current advisory data. The full audit currently has 11 high findings, while production-only audit has zero. Do not use `npm audit fix --force` without a tested migration plan for the proposed Vite downgrade and Tailwind major upgrade.

2. Install/use Python 3.11 in an isolated environment and resolve the temporary-directory write restriction so pip can extract wheels. Then install `backend/requirements.txt`, run `pip check`, pytest, and Alembic validation.
3. Install PostgreSQL 16 locally with the official Windows installer ([PostgreSQL Windows downloads](https://www.postgresql.org/download/windows/)) or install Docker Desktop if appropriate for this machine. Do not run migration or seed commands against production. Provision a disposable database named `milkroute_test` and run the documented PostgreSQL migration/schema/integration checks.
4. Browser-test registration, login, all role workspaces, landing navigation/catalog states, and the critical workflows against the disposable environment.
5. Only after those checks pass, configure an isolated staging Supabase project, Render service, and Vercel project; verify health and E2E workflows before considering production.

## Release decision

**NOT READY FOR COLLEGE REVIEW through a verified live URL.** The landing page and review documentation are in place, but the frontend build, backend tests, PostgreSQL migrations/integration, browser workflows, and staging deployment remain unverified. No deployment URL or demo credential is represented as live evidence.

# Milkroute Live Deployment Gaps

> **Superseded status (2026-11-19):** This report reflects the earlier PostgreSQL/Supabase configuration. The active plan is MySQL 8 with optional TiDB for review; see `DEPLOYMENT.md`, `TEST_REPORT.md`, and `STAGING_VERIFICATION.md` for current state.

**Status date:** 2026-11-18
**Decision:** Not ready for real-user traffic.

## Code and Git

- Actual local clone: branch `copilot/functional-dairyflow-app`, HEAD `45056c3`.
- Working tree contains existing user changes plus the latest local edits. No commit or push has been made.
- Runtime stack is configured for GitHub, Vercel, Render, and Supabase PostgreSQL. Redis, Celery, and Sentry were removed from the app/runtime configuration.

## Provider setup still required

- **Vercel:** owner-supplied site `https://milk-dairy-management-xi.vercel.app/` is not verified here. Set `VITE_API_URL` to the actual Render API origin plus `/api`; redeploy after changes.
- **Render:** `render.yaml` and `render.demo.yaml` are templates. No Render service URL/deployment exists in this evidence. Configure encrypted database and signing secrets plus the exact frontend origin.
- **Supabase:** no project connection is configured. Create an isolated review database, validate the baseline on a disposable PostgreSQL database first, then apply to the new review schema.
- **GitHub Actions:** workflow execution is not available from the current local checks. Push the feature branch and review every job result.

## Application gaps

- Backend test suite is blocked before collection because `python-dotenv` is missing; dependency installation was not completed.
- Vite build is blocked in this Codex process by esbuild `spawn EPERM`.
- No disposable PostgreSQL service was available, so migrations and integration/concurrency tests did not run.
- The supplied npm audit result reports 11 high findings; rerun audit after resolving toolchain advisories.
- Automatic recurring scheduling is not configured. Admins can generate deliveries from the dashboard or run one-shot commands; no scheduler service is included.
- Password-reset email and outbound email notifications require SMTP settings, currently disabled. Public password recovery is not fully provisioned for live users.
- Payment recording is manual only; there is no online payment gateway.
- No staging role E2E, backup/restore drill, or live health check has been verified.

## Next steps

Run CI from GitHub, fix all failures, complete PostgreSQL validation in CI, configure isolated Render/Supabase/Vercel staging, and verify all roles and recovery paths. Do not represent the app as production-ready until this evidence exists.

# Milkroute Live Deployment Gaps

**Checked:** 2026-11-19
**Decision:** Not verified as production-ready.

## Owner-supplied provider details

- Vercel frontend: `https://milk-dairy-management-xi.vercel.app/`.
- Render API: `https://milk-dairy-management-72ik.onrender.com`.
- Database: TiDB Cloud Starter, MySQL-compatible, with the owner selecting `milkroute_review`.
- Owner reported a previous `/api/health/ready` response with `database: ok`. This confirms database connectivity only and predates the schema-aware readiness update in the current branch.

## Gaps to close

1. **Code deployment:** Changes in this checkout are on `copilot/functional-dairyflow-app` and are not yet verified on GitHub Actions or in deployed Render/Vercel commit IDs.
2. **Database schema:** No migration was executed from this checkout. Apply `20261118_0001` only after confirming the review database is empty; verify its tables and migration revision.
3. **Readiness:** After deploying the new schema-aware route, expect `/api/health/ready` to return 503 until all model tables exist; after migration it should return 200 with database and schema checks `ok`.
4. **Full-stack workflows:** No current browser E2E run for Admin, Customer, and Delivery roles has been recorded.
5. **Operations:** Redis/Celery jobs, SMTP email, database backup/restore, and uptime/error monitoring are not verified as provisioned services.
6. **Security:** A TiDB password and Render Deploy Hook were exposed earlier in chat. Rotate both; never share the replacements or add them to Git.

## Provider variables to confirm privately

- Render: `APP_ENV=production`, TiDB `DATABASE_URL` with PyMySQL and TLS/CA, unique `JWT_SECRET_KEY` and `QR_SECRET` (32+ characters), and exact `FRONTEND_ORIGIN=https://milk-dairy-management-xi.vercel.app`.
- Vercel: `VITE_API_URL=https://milk-dairy-management-72ik.onrender.com/api`, then redeploy.

Do not claim production readiness until CI, the review migration/schema, all role workflows, deployed health, and recovery evidence have been confirmed.

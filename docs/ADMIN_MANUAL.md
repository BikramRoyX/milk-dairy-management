# MilkRoute Administrator Manual

**Application:** MilkRoute — Milk Dairy Management and Home Delivery System

## Administrator access

Sign in with an administrator account. When the deployment owner enables self-registration, approved administrators can create an account from the Dairy administrator portal using the private `ADMIN_REGISTRATION_KEY`; enter the dairy business name and service area during signup. Otherwise, the deployment owner may provision the initial account. Never use demo seed credentials in staging or production. Sign out when finished. Do not share administrator sessions.

## Daily operations

1. **Customers:** find or create customer accounts, review contact/address data and account status. Confirm identity and address before changing them.
2. **Employees:** create delivery executive accounts and maintain active status, assigned area and vehicle information. Deactivate accounts when access should end.
3. **Products:** maintain product name, category, unit, price and availability. Do not alter stock directly through product edits when the inventory ledger workflow is available.
4. **Inventory:** record restocks, adjustments (with reason), or supplier receipts. Review low-stock warnings and movement history. Keep supplier receipts and physical counts aligned.
5. **Orders:** inspect customer orders and apply supported fulfilment/cancellation transitions. Cancellation reverses stock once where the API transition permits it.
6. **Subscriptions:** review active plans and customer changes. Generate each delivery date from the Delivery Management page; the operation is safe to retry. No automatic schedule runner is configured.
7. **Deliveries:** review the schedule, assign only an executive eligible for the customer's area, and monitor completed/failed/expired results. Delivery executives confirm through assigned QR verification.
8. **Billing:** generate a month for eligible customer deliveries and review line items and balances. The API has a customer/month/year uniqueness constraint. Do not repeatedly retry a timed-out request without checking the bill list.
9. **Payments:** record a received manual payment with the supported method/reference and an idempotency key. This records a transaction; it does not charge a card or bank account.
10. **Complaints:** assign, update status, and enter resolution notes. Maintain a clear audit trail.
11. **Analytics and reports:** review summaries and download supported CSV/XLSX/PDF exports. Exports may include customer/business data; store them only in approved access-controlled locations.
12. **Settings:** configure environment settings through the hosting provider's secret manager, not through source files or browser code.

## Operational controls

- Keep `FRONTEND_ORIGIN` set to the exact HTTPS production frontend origin. Never use wildcard CORS.
- Keep `DATABASE_URL` and JWT/QR secrets in provider-managed secrets. Rotate secrets through a planned session/token invalidation process.
- Target storage follows the approved synopsis: MySQL 8. TiDB Cloud Starter is an optional MySQL-protocol-compatible review database, not Oracle MySQL 8. Hosted connections require TLS.
- Do not apply legacy `backend/schema.sql` to a database. The first Alembic revision is only for a fresh empty schema; later changes require separate reviewed migrations and an approved backup/deployment procedure.
- Generate delivery schedules through the admin delivery page. Schedule and invoice commands are also available as one-shot Render Shell commands; there is no background worker or automatic schedule.
- Readiness is `GET /api/health/ready`; liveness is `GET /api/health/live`. Readiness checks the configured database.
- Follow [DEPLOYMENT.md](DEPLOYMENT.md) for backup, restore, rollback and monitoring requirements. Restore drills must target an isolated database.

## Incident response

For a failed deployment, stop further rollout, check readiness/provider logs, and roll back the app to the last healthy immutable deployment if the schema remains compatible. Do not restore over a live database or run destructive SQL automatically. For suspected account compromise, deactivate the account, revoke sessions by disabling/resetting credentials, preserve relevant audit logs, and rotate affected secrets with the technical operator.

## Important release limitation

Release readiness is **unverified**: staging, migrations, restore drills and end-to-end workflows have not been verified. See [TEST_REPORT.md](TEST_REPORT.md) and [KNOWN_ISSUES.md](KNOWN_ISSUES.md) for available evidence. This manual is operational guidance, not proof that production has been deployed or approved.

# Milkroute Security Review

**Review date:** 2026-11-19
**Review type:** Static source/configuration review plus SQLite tests and dependency audit
**Release decision:** **NO-GO for real-user production; database and staging gates remain open.**

## Scope and limits

Reviewed authentication, role/ownership checks, password reset, QR verification, inventory/billing transactions, CORS/configuration, migrations, frontend token handling, deployment configuration, tests, and npm dependencies. This was not a penetration test. No MySQL/TiDB migration or live browser security test was run. The local checkout is a feature branch; current GitHub Actions and provider commit IDs are not yet verified.

## Controls observed

- Passwords use bcrypt, bounded to its 72-byte input limit. JWTs expire, logout revokes tokens, and password reset/user deactivation invalidates existing tokens.
- Backend routes enforce roles and ownership for customer-scoped orders, addresses, invoices, deliveries, complaints, and notifications.
- ORM queries are used for business operations. Inventory, invoice/payment, and QR confirmation changes are transaction-oriented and have uniqueness/idempotency protections.
- QR verification binds HMAC data to delivery/customer/subscription/date/expiry, requires the assigned executive, and prevents reuse through delivery state.
- CORS is restricted to configured `FRONTEND_ORIGIN`; no wildcard origin is configured in the reviewed source.
- Frontend keeps bearer JWTs in `sessionStorage`; this reduces cookie CSRF exposure but leaves same-origin script access risk.
- No upload endpoints or user-controlled persistent file store were found.
- `npm audit` reports 0 vulnerabilities after pinned dependency updates; this is dependency advisory evidence, not a full security proof.
- `/api/health/ready` now checks expected application tables as well as DB connectivity. Two SQLite tests cover healthy and missing-schema responses.

## Findings

| Severity | Finding | Required action |
|---|---|---|
| **High** | MySQL 8/TiDB migration, schema constraints, transactions, and concurrency were not executed against a disposable database. | Run migration/schema/integration CI and TiDB review DB validation. The baseline is for an empty schema only. |
| **High** | A TiDB password and Render Deploy Hook were exposed in chat. | Revoke/rotate both and ensure replacement values are only in private provider settings and absent from Git history/logs. |
| **High** | No deployed three-role E2E, backup/restore rehearsal, or current staging commit verification exists. | Verify the exact deployed commit and run synthetic Admin, Customer, and Delivery workflows plus restore rehearsal. |
| **Medium** | Password reset request/confirm lack rate limits. | Add bounded throttling to reduce email abuse and reset-token storage growth. |
| **Medium** | SMTP delivery failure can return `503` for a known account while unknown accounts receive the generic `200` response. | Keep the public response uniform and send operational details only to logs/monitoring. |
| **Medium** | Staff creation does not validate optional `vehicle_number` as strictly as staff update. | Validate type and maximum length on create. |
| **Medium** | `sessionStorage` token can be read by same-origin injected scripts; CSP/security headers were not verified. | Review token-storage tradeoffs and add suitable security headers/CSP before real-user traffic. |
| **Medium** | Schema comparison does not cover all non-unique indexes/check constraints; no DB execution occurred. | Extend schema comparison and verify it against the disposable MySQL schema. |
| **Medium** | Legacy unregistered operations blueprint contains weaker authorization/stale fields. | Keep it unregistered or remove/update it before any future route registration. |
| **Medium** | Large exports and some list/report endpoints have not been profiled with production-scale data. | Profile query counts, pagination, and memory use before scaling. |

## Test evidence

Backend SQLite suite: **83 passed, 4 skipped**; skipped tests require a MySQL test DB. Frontend clean install, production build, and `npm audit` passed; audit found **0 vulnerabilities**. MySQL/TiDB security/concurrency, penetration testing, browser E2E, and staging checks remain unrun. See `TEST_REPORT.md` and `KNOWN_ISSUES.md`.

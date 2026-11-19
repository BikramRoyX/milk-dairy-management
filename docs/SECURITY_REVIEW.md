# MilkRoute Security Review

> **Status note (2026-11-19):** PostgreSQL-specific findings below are historical and superseded by the current MySQL/TiDB-targeted findings in `KNOWN_ISSUES.md` and `TEST_REPORT.md`. The database rewrite has not passed runtime integration tests; release status remains **NO-GO** until CI and staging evidence is recorded.

**Review date:** 2026-11-17  
**Review type:** Static, release-focused source/configuration review  
**Release decision:** **NO-GO — not production-ready**

## Scope and limits

Reviewed the Flask configuration, authentication and authorization code, password reset, ownership checks, QR verification, database models/schema tooling, reporting/file responses, frontend token handling, dependency manifest, CI workflow, and existing test sources. This workspace is an extracted source tree with no `.git` directory, so branch, commit, full history, and remote CI status could not be verified. No production service or database was contacted.

This was not a penetration test. Runtime test execution was blocked by missing Python dependencies and a Vite/esbuild process permission failure. The secret check was a source-text pattern scan, not a history-aware secret scanner.

## Controls observed in source

- Passwords are hashed with bcrypt (`backend/routes/auth.py`). Password input is limited to bcrypt's 72-byte maximum.
- Access JWTs expire after 8 hours. Logout revokes the JWT; user deactivation and password reset increment `auth_version`, and the JWT blocklist checks both (`backend/config.py`, `backend/app.py`, `backend/routes/auth.py`).
- API role checks are server-side. Customer address, order, invoice, delivery QR, complaint, and notification operations include ownership checks or owner-scoped queries. These controls were reviewed statically; the test suite did not execute in this environment.
- SQL reads and writes use SQLAlchemy expressions/ORM. No raw SQL interpolation was found in the reviewed route/service code.
- The frontend sends the JWT in an `Authorization` header, not an automatically attached auth cookie, so classic ambient-cookie CSRF is not apparent. React-rendered values are escaped by default and no `dangerouslySetInnerHTML` use was found. CSRF/XSS were not exercised in a browser; the `sessionStorage`/CSP risk below remains.
- Reset tokens are random, stored as SHA-256 digests, expire, are single-use, and invalidate the user's prior JWTs.
- QR signatures use HMAC, nonce, delivery/subscription/date/expiry inputs, assignment checks, expiry checks, and terminal delivery states to prevent replay. Verification and stock updates share a transaction.
- CORS uses one configured origin (`FRONTEND_ORIGIN`); no wildcard origin was found. Production must set this to the exact deployed frontend origin.
- No upload endpoint or user-controlled file storage was found. PDF and QR responses are generated in memory; invoice and QR endpoints perform role/ownership checks.
- No hardcoded production credential pattern was found in the source scan. `.env.example` contains placeholders; `.env` is ignored.

## Findings by severity

| Severity | Finding | Evidence and release impact |
|---|---|---|
| **High** | Dependency audit has unresolved high-severity findings | The last available npm install/audit output reported **7 vulnerabilities (6 high, 1 moderate)**. The current shell has no `npm`, so `npm audit` could not be rerun and the package/advisory breakdown is not available here. Resolve and record a fresh audit before release. |
| **High** | PostgreSQL baseline and recovery path are not verified against a real disposable PostgreSQL service | Flask-Migrate/Alembic and a PostgreSQL baseline now exist, but this environment could not install dependencies or run a PostgreSQL server. The baseline is restricted to an empty database; it does not convert existing MySQL data. |
| **High** | Release tests and schema validation are not verified | Backend tests stop during import because `python-dotenv` is unavailable; dependency installation failed on local pip file-write permissions. MySQL tests and live schema comparison were not run. The frontend build fails at esbuild spawn with `EPERM`. Do not deploy based on static review alone. |
| **Medium** | Password-reset endpoints are not rate-limited | Login has a database-backed attempt limit, but `/auth/password-reset/request` and `/auth/password-reset/confirm` have no corresponding throttle (`backend/routes/auth.py:133,160`). Request flooding can cause email abuse and reset-token storage growth. |
| **Medium** | Reset mail failure can distinguish existing accounts | When SMTP is configured and sending fails for an active account, the request returns `503`; unknown addresses receive the generic `200` response (`backend/routes/auth.py:133-158`). Normalize this response while logging/alerting internally to avoid account enumeration during mail outages. |
| **Medium** | Optional staff vehicle input is not validated on create | `create_staff` passes `vehicle_number` directly to a `String(20)` column without checking type/length, unlike the update path (`backend/routes/auth.py:186-205,236-240`). Reject invalid values before persistence. |
| **Medium** | JWT is accessible to same-origin JavaScript | The access token is stored in `sessionStorage` (`frontend/src/auth.jsx:17`, `frontend/src/api.js:7`). A same-origin script injection can read it. No Content-Security-Policy/security-header configuration was found. React's normal escaped rendering and the absence of `dangerouslySetInnerHTML` reduce current exposure, but do not remove the token/CSP risk. |
| **Medium** | Legacy MySQL schema validation omits indexes and check constraints | `backend/scripts/validate_mysql_schema.py` remains limited. The new PostgreSQL validator compares indexes and named check constraints, but it could not be executed locally because the backend dependencies and PostgreSQL service were unavailable. |
| **Medium** | Unregistered legacy operations blueprint has weaker role checks and stale model fields | `backend/routes/operations.py` is not registered by `register_routes`, so its endpoints are not currently exposed. If it is registered later, several handlers use JWT-only checks without role/owner enforcement and refer to obsolete model attributes. |
| **Medium** | Sensitive-query and large-export performance is unmeasured | Multiple APIs and reports use unbounded `.all()` queries and lazy relationships (examples: `backend/routes/reports.py`, `backend/routes/billing.py`, `backend/routes/deliveries.py`). No query profiling or production-scale dataset test ran. See `KNOWN_ISSUES.md`. |

No critical vulnerability was confirmed by this static review. The absence of a confirmed critical issue is not a release clearance; the high-severity blockers above remain open.

## Security test coverage status

Existing tests cover bcrypt behavior, login throttling, logout/password-reset invalidation, selected role/ownership cases, notification isolation, and QR replay/failure paths. They could not be run because the test import fails before collection. There is no automated browser E2E test suite, and no live MySQL security/concurrency run was performed. See `TEST_REPORT.md` for exact commands and outcomes.


# Milkroute Project Audit Report

**Project:** Milk Dairy Management and Home Delivery System
**Brand:** Milkroute
**Audit date:** 2026-11-21
**Checkout:** `copilot/functional-dairyflow-app`, HEAD `e0e98bf`
**Audit scope:** Source/configuration review and locally available checks. No application code, production database, deployment, Git history, or credentials were changed.

## Executive summary

Milkroute has a substantial React/Vite frontend and Flask/SQLAlchemy backend, three role-specific experiences, MySQL-compatible configuration, migrations, authentication, product/order/subscription/delivery/inventory/billing/reporting endpoints, and an existing automated test suite. The repository is not independently proven production-ready by this audit: no hosted environment was accessed, no visual browser matrix was run, MySQL tests were skipped in the local test run, and automated recurring jobs/email depend on external services and configuration.

The most actionable verified gaps are the lack of a multi-product cart, checkout proceeding when no driver is available for the delivery area, and API lists that load a fixed first page without controls to reach later pages. Recurring subscriptions also require an administrator action unless Celery/Redis worker and beat are deployed. Mobile and desktop CSS has several breakpoints, but pixel-level behavior at the requested viewport matrix remains unverified.

### Status vocabulary

- **Complete:** source and local tests support the end-to-end behavior within the stated local environment.
- **Partial:** part of the workflow exists, with a specific missing step or operational dependency.
- **Missing:** no implementation was found in the inspected application paths.
- A rendered page alone is not treated as evidence that its full workflow works.

## 1. Project architecture overview

| Layer | Actual implementation |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS, React Router, Axios, React Hook Form, Chart.js/react-chartjs-2, Lucide React. Main role routes are in `frontend/src/App.jsx`; workspace pages are selected in `frontend/src/pages/WorkspacePage.jsx`. |
| API | Flask application factory in `backend/app.py`; API blueprints in `backend/routes/`; shared business logic in `backend/services/`. |
| Data | SQLAlchemy models in `backend/models.py`; Alembic/Flask-Migrate scripts under `backend/migrations/`; MySQL protocol driver is PyMySQL. SQLite is used for fast tests; CI config describes disposable MySQL integration validation. |
| Authentication | bcrypt password hashes, JWT access tokens, revocation/auth-version checks, public endpoint rate limits, role decorators, portal-role match, customer ownership checks. Frontend stores access tokens in `sessionStorage`. |
| Hosting configuration | Render service template in `render.yaml`; Vercel SPA rewrite/build configuration in `frontend/vercel.json`. These files do not prove the corresponding accounts or live services are configured. |
| Background work | Celery tasks and Redis configuration exist but are opt-in (`CELERY_ENABLED=false` in the deployment template). Email is also optional and requires SMTP. |

### Main data flow

React calls the centralized Axios client (`frontend/src/api.js`) using `VITE_API_URL`, sends a bearer JWT, and handles common API errors. Flask blueprints enforce role and record ownership, then use SQLAlchemy transactions for orders, delivery verification, stock ledger entries, payments, and audit/notification records. The checked-in API inventory is `backend/API.md`.

## 2. Current feature inventory

| Feature | Status | Problem / evidence | Priority |
|---|---|---|---|
| Authentication and role portals | Complete (local tests as of audit date) | Customers register publicly; administrator signup requires `ADMIN_REGISTRATION_KEY` and records business name/service area; delivery accounts are admin-created. Portal selection is checked against stored role. Password recovery delivery still depends on SMTP. Latest changes are not covered by this audit's test run. | P1 |
| Product management/catalogue | Complete (local tests) | Admin CRUD/deactivation and public active catalogue are wired. Product images use URLs/local public assets; runtime availability of third-party image URLs was not tested. | P2 |
| Cart and checkout | Partial | `ProductsPage` keeps a quantity per product and posts one product per `/orders/` request. There is no cart with multiple line items, address selection, or review/confirmation step in the customer UI, though the API accepts multiple items and an optional address. | P1 |
| Order management | Partial | Customer orders are created transactionally with stock movements and deliveries; admins can view and cancel/fulfill under status checks. Orders may be accepted with no area-matched executive and remain unassigned. | P1 |
| Subscriptions | Partial | Daily/weekly/monthly plans, pause/resume/cancel/skip and generation exist. Automatic generation is inactive without a deployed Celery worker/beat and Redis; admin must generate schedules manually. | P1 |
| Delivery management | Complete (local API tests), operationally partial | Assignment, daily route, failed status, QR, replay checks, history, and admin retry are implemented. Availability of staff for every area is not guaranteed by order creation. Browser-camera permission/device tests were not run. | P1 |
| Inventory | Complete (local tests) | Stock movement ledger and transactional updates are present; order stock is reserved/deducted at order time, subscription stock at delivery confirmation. Live MySQL lock/concurrency behavior was not verified in this audit. | P1 |
| Billing and payments | Partial | Itemized bills, manual payment records, PDF and idempotency/uniqueness logic exist. A payment row records money received; it does not collect online payment. Monthly automatic billing requires Celery/Redis. | P1 |
| Reports and analytics | Partial | Server-side exports and dashboard metrics exist. Report freshness and large dataset performance were not exercised against a populated hosted DB. | P2 |
| Notifications | Partial | In-app notifications are transactional for many events. Email is optional and disabled until valid SMTP is configured. Some operational failures (for example, unavailable driver at checkout) need a clearer user/admin outcome. | P2 |
| Profile and addresses | Partial | Customer profile/address endpoints and profile UI exist. Checkout does not expose address choice; order defaults to account address if none is supplied. | P1 |
| Suppliers | Complete (source and API coverage) | CRUD, purchase, receipt and movement records exist. Full hosted workflow was not verified. | P2 |
| Admin settings | Partial | Admin navigation includes Settings and a page exists, but the repository should be reviewed against actual organization settings needs before claiming it manages runtime configuration. Secrets must remain in host environment settings. | P3 |

## 3. UI/UX issues

### UX-01 — Multi-product order flow is absent

- **Severity:** High (P1)
- **File/component:** `frontend/src/pages/WorkspacePage.jsx`, `ProductsPage` (`placeOrder` around the product action handlers)
- **Finding:** Each product action immediately creates a separate order. The customer cannot collect multiple products, inspect a cart total, choose a saved address, or review one combined order before submission.
- **Why it matters:** A normal household delivery purchase becomes repetitive and produces multiple order/delivery records, complicating customer history and operations.
- **Recommendation:** Add a client cart with line items and server-calculated summary; pass all items and selected customer-owned address in one idempotent checkout request. Keep stock/price validation on the server.
- **Acceptance criteria:** Customer can add multiple available products, edit/remove quantities, select an active own address and delivery date, see a server-confirmed total, submit once, and see one order with the expected delivery rows after refresh. Duplicate submission does not create duplicate orders.

### UX-02 — Mobile quick navigation has tiny labels and omits most destinations

- **Severity:** Medium (P2)
- **File/component:** `frontend/src/App.jsx` (`mobileNavKeys`, mobile dock); `frontend/src/style.css` (`.mobile-dock-link`)
- **Finding:** The fixed mobile dock shows only four role destinations plus “More”; labels use 8px text and ellipsis. Other pages require opening the slide-out sidebar. This is a compact but low-readability touch navigation pattern.
- **Why it matters:** Customers and staff may miss less prominent tasks and have difficulty reading/tapping navigation on small devices.
- **Recommendation:** Keep the dock to the highest-frequency destinations, raise label readability, and make the “More” drawer an explicit accessible menu with visible focus, escape-to-close, and focus return.
- **Acceptance criteria:** At 320–430px, all five dock controls remain readable/tappable, the drawer lists every role-authorized route, keyboard users can open/close it, and no content is obscured by the fixed dock.

### UX-03 — Browser-native prompts and confirms are inconsistent

- **Severity:** Low (P3)
- **File/component:** `frontend/src/pages/WorkspacePage.jsx`, inventory adjustment and deactivate flows
- **Finding:** Some actions use `window.confirm()` and inventory adjustment uses `window.prompt()`, while other forms use the shared modal/toast components.
- **Why it matters:** Native dialogs have inconsistent styling and limited contextual validation, particularly on mobile.
- **Recommendation:** Replace these with the existing accessible Modal/FormField/Toast pattern when touching those workflows.
- **Acceptance criteria:** Destructive and stock-adjustment actions show contextual details, validate input before submission, and announce the result without browser-native dialogs.

### UX-04 — No cart-level cost review

- **Severity:** Medium (P2)
- **File/component:** `frontend/src/pages/WorkspacePage.jsx`, customer catalogue
- **Finding:** The product card shows each item's live unit price, but there is no combined subtotal or checkout summary before the order is posted.
- **Why it matters:** The customer cannot review the aggregate cost of a multi-product purchase (currently impossible because of UX-01).
- **Recommendation:** Add server-confirmed order preview/response summary to cart checkout; do not trust a client-only total for billing.
- **Acceptance criteria:** Checkout shows line subtotals and server total and clearly reports price/stock changes before final placement.

## 4. Spacing and alignment issues

No browser screenshot inspection was available in this audit, so pixel-level misalignment is **not verified**. Source-level review shows a consistent base token set and shared surfaces/buttons, but the following responsive pressure points warrant visual verification:

- **LAY-01 (Medium/P2):** `frontend/src/style.css`, `.topbar`, `.content-area`, `.page-title`, `.table-toolbar`: desktop padding is 34–36px and shrinks at 1120px/760px. Validate dense tables, date filters and multi-button toolbars at 768px and 992px.
- **LAY-02 (Low/P3):** `frontend/src/style.css`, `.app-footer`: footer text uses 8px on mobile and two content spans. Check 320px wrapping and readability.
- **LAY-03 (Low/P3):** shared `Button` defaults to `white-space: nowrap`; catalog/actions and modal action rows can wrap their containers on narrow widths. Confirm long translated/status labels do not force horizontal overflow.

## 5. Responsive breakpoint issues

### What source review verifies

`frontend/src/style.css` includes responsive rules at 1120px, 900px, 760px, 680px, and 480px, with a mobile sidebar/dock, stacked layouts, scrollable tables, two-column stats, and reduced-motion handling. `body` has `min-width: 320px`, so 320px is the intended lower bound.

### What was not verified

No browser automation or screenshot/device inspection was run. The requested widths (320, 360, 375, 390, 430, 576, 768, 992, 1024, 1280, 1366, 1440, 1920) cannot be marked passed based on CSS inspection or a production build.

### Responsive findings

- **RSP-01 — Medium/P2:** `frontend/src/style.css`, `.mobile-dock-link` and fixed `.mobile-dock` (760px breakpoint). Five equal columns plus 8px labels can truncate longer destinations at 320px; the dock is fixed and correctness of bottom padding must be visually checked on iOS safe-area and Android browsers.
- **RSP-02 — Medium/P2:** `frontend/src/style.css`, `.table-scroll` uses horizontal overflow (line near 113). This prevents page-wide overflow but still requires horizontal swiping for wide admin tables; mobile card transformation or priority columns may improve delivery/customer tasks.
- **RSP-03 — Low/P3:** breakpoints are split across dashboard/base styles and later catalogue-specific overrides (`900/680` and `760/480`). This is not automatically broken, but it makes cascade reasoning harder. Consolidate around documented layout tokens only after viewport verification.
- **RSP-04 — Not tested:** Login landing, modal position/scroll, drawer keyboard focus, QR scanner camera controls, and charts at narrow sizes need browser/device QA.

### Required viewport checklist

At each requested width verify no page-level horizontal scrolling; sidebar/dock and drawer usable; headings/actions wrap; catalogue cards/images preserve aspect ratio; tables remain operable; forms and modal controls fit; fixed elements do not cover content; keyboard focus remains visible. Record screenshots and any issues per role/page.

## 6. Workflow issues

### FLOW-01 — Checkout can leave delivery unassigned

- **Severity:** High (P1)
- **File/component:** `backend/routes/orders.py`, `_select_delivery_exec()` and `create()`; `frontend/src/pages/WorkspacePage.jsx`, `ProductsPage`
- **Finding:** `_select_delivery_exec()` returns `None` when no active executive is assigned to the order's area. Order creation still inserts pending delivery rows with `exec_id=None` and returns success. The customer UI reports an order scheduled, without warning that no driver is assigned.
- **Why it matters:** An apparently accepted order can have no operational owner and may never appear in an executive's route.
- **Recommendation:** Either reject checkout with a clear retryable response when there is no route capacity, or explicitly accept it as “awaiting assignment,” notify admins, surface this state to the customer, and require admin assignment before the scheduled date.
- **Acceptance criteria:** No order silently enters a driverless state. If awaiting assignment is allowed, admin queue and customer status clearly expose it and assignment changes are audited/notified.

### FLOW-02 — Recurring schedules are not automatic by default

- **Severity:** High (P1 operational)
- **File/component:** `render.yaml`; `backend/tasks.py`; `backend/celery_app.py`; `backend/background_tasks.py`; `backend/routes/deliveries.py`
- **Finding:** Deployment template sets Celery disabled. Subscription deliveries require admin clicking **Generate subscriptions** or an explicit command until Redis, worker and beat are deployed and monitored.
- **Why it matters:** A recurring subscription can exist without the next delivery being generated if an operator forgets the manual schedule action.
- **Recommendation:** For live recurring service, configure a separate Celery worker and beat with Redis, add worker heartbeat/health monitoring and an idempotent missed-run recovery procedure. Otherwise communicate the manual step clearly and block subscriptions beyond a manageable horizon.
- **Acceptance criteria:** A staging subscription receives the correct scheduled rows without a manual click; retry/concurrency/timezone checks pass; worker loss is detectable and missed runs can safely recover.

### FLOW-03 — Customer address choice is not exposed at checkout

- **Severity:** Medium (P1/P2)
- **File/component:** `frontend/src/pages/WorkspacePage.jsx`, `ProductsPage`; `backend/routes/orders.py`, `create()`
- **Finding:** API accepts an optional `address_id` and checks ownership, but catalogue `placeOrder` does not send one. Orders use the account's default address.
- **Why it matters:** Customers with multiple saved addresses cannot direct an order to the intended location.
- **Recommendation:** Add address selection in cart checkout and validate selection server-side as the current API does.
- **Acceptance criteria:** Customer sees only active own addresses and the selected address appears in order/admin/driver route after refresh.

### FLOW-04 — Delivery date semantics need clear UI guardrails

- **Severity:** Medium (P2)
- **File/component:** `frontend/src/pages/WorkspacePage.jsx`, `ProductsPage`; `backend/routes/orders.py`
- **Finding:** Product ordering offers a date picker and backend validates date/business window. Verify disabled dates and explanatory text in browser QA; no checkout confirmation step currently summarizes the selected date with address and total.
- **Why it matters:** Wrong dates are difficult to correct after immediate order creation.
- **Recommendation:** Include date in cart review and make the allowed window visible before placing the order.
- **Acceptance criteria:** Past/out-of-policy dates cannot be submitted; API errors are shown next to the date field; successful date is shown in order and delivery history.

### FLOW-05 — Password reset is operationally conditional

- **Severity:** Medium (P2)
- **File/component:** `backend/routes/auth.py`, `request_password_reset()`; environment templates
- **Finding:** Reset uses a generic response and only sends a token when SMTP is configured. With default email notifications disabled/no SMTP, no user-accessible reset path completes.
- **Why it matters:** Users who lose credentials depend on an administrator or manual support process.
- **Recommendation:** Configure a real SMTP provider and test delivery/expiry/one-use behavior in staging before advertising reset as active.
- **Acceptance criteria:** Reset email arrives in a staging mailbox, does not reveal account existence, expires, is single-use, and invalidates prior tokens.

## 7. Missing and incomplete features

- Persistent multi-product cart and combined checkout: **Missing** (see UX-01).
- Customer-selectable saved delivery address at order checkout: **Missing in UI**, API support exists.
- Explicit customer order cancellation: **Missing in customer UI**; cancellation is admin-only via API. Policy/time window should be defined before exposing cancellation.
- Automatic daily subscription delivery generation and monthly billing: **Partially implemented**, requires separate Redis/Celery worker/beat and evidence it is running.
- Password-reset email: **Partially implemented**, SMTP required.
- Online payment collection: **Not implemented by design**; available endpoint records manual payment only.
- Admin ability to assign an unassigned order delivery exists, but checkout does not ensure that assignment succeeds or communicate an awaiting-assignment state.
- Large lists: table has client-side search/page over received rows; several UI calls request a fixed first API page (often 100), so records beyond that page cannot be reached through the current component.
- No frontend automated test/lint script is defined in `frontend/package.json`; production build is the only configured frontend check found.
- Browser-based E2E scenarios are documented in `frontend/E2E_SCENARIOS.md`, but no evidence of an executable browser test runner is present in the package scripts.

## 8. Backend and API issues

- **API-01 — High/P1:** List handling is inconsistent for larger datasets. `DataTable` paginates only the rows it receives (`frontend/src/components/ui.jsx`); several pages call `?page=1&per_page=100` or read a fixed maximum. The API supports pagination for selected resources, but the UI offers no server-page controls. Add a shared server-side pagination/search/filter pattern.
- **API-02 — Medium/P2:** `/subscriptions/mine`, `/subscriptions/all` (capped), `/deliveries/mine`, `/deliveries/today`, and some report/queue endpoints return full arrays or a fixed limit rather than a common page envelope. Documented caps can hide older records as data grows. Standardize envelopes and date/status filters.
- **API-03 — Medium/P2:** `backend/routes/orders.py` selects the least-loaded executive by issuing a count query per candidate (`_select_delivery_exec`). Schedule generation has similar per-record selection behavior in `backend/services/delivery.py`. This can become query-heavy with many routes/subscriptions; use grouped counts in one query and confirm indexes with query plans.
- **API-04 — Medium/P2:** API docs, frontend calls and endpoint payloads should remain contract-tested. There is no generated OpenAPI schema in the inspected tree; `backend/API.md` is manually maintained.
- **API-05 — Low/P3:** `frontend/src/pages/WorkspacePage.jsx` has a monolithic role/page switch file containing many forms, tables and business UI. Split by feature with shared hooks only after behavior tests exist to reduce regression risk.

## 9. Database issues

- Schema has primary/foreign keys, check constraints, unique idempotency constraints, and indexes for several high-use paths (`backend/models.py`). Transactional code uses row locks for stock/order/delivery/payment workflows.
- Migrations are present. The currently checked out tree contains uncommitted migration files `20261120_0002_product_images.py` and `20261121_0003_order_deliveries.py`; they are part of the current local working tree, not the last commit. Review and commit them intentionally before relying on the deployed branch.
- **DB-01 — High/P1:** Do not deploy code that references `image_url`/order delivery source columns without applying the corresponding migrations first. Acceptance is `flask db current` at head and readiness schema check against a disposable/staging DB; this audit did not alter any live DB.
- **DB-02 — Medium/P2:** MySQL/TiDB migration, row-lock concurrency, migration rollback/recovery, and production backup restore were not run here. SQLite passing does not validate these semantics.
- **DB-03 — Medium/P2:** `CustomerAddress` supports multiple records and defaults, but no database constraint shown in model layer enforces at most one `is_default=true` address per user. Service code should be validated under concurrent updates; prefer transactional reset plus dialect-compatible constraint strategy.
- **DB-04 — Low/P3:** Test environment has many permission-denied temporary directories under `backend/` (see test result). They are not source files but interfere with invoking pytest from the backend root; the test command should explicitly target `tests/` and these temp artifacts should be cleaned safely by the local environment owner.

## 10. Security risks

### Positive controls observed

- Passwords are bcrypt-hashed; role decorators and owner checks are present.
- JWT revocation, expiration/auth-version checks, unique production secrets, exact HTTPS frontend origin, MySQL TLS configuration, and test-database URL guards exist.
- QR verification checks assignment, date, expiry, HMAC and pending state; duplicate use is rejected.
- SQLAlchemy parameterized ORM queries are used for inspected route filters; no direct user-string SQL interpolation was found in the reviewed paths.
- Seed logic and README explicitly describe synthetic review data and prohibit it in production.

### Findings

- **SEC-01 — Medium/P2:** Bearer tokens are stored in `sessionStorage` (`frontend/src/api.js`, `frontend/src/auth.jsx`). This limits persistence to the tab session but remains readable by same-origin JavaScript if an XSS defect is introduced. Keep strict output handling/CSP and consider a same-site HttpOnly cookie architecture if the threat model grows; cookies require CSRF controls.
- **SEC-02 — Medium/P2 operational:** Optional review demo credentials are shared fictional accounts (`README.md`, `frontend/src/pages/LoginPage.jsx`). If enabled on a public review site, any visitor can alter shared demo records. Keep the review DB isolated, reseed/reset regularly, remove personal data, and never enable in production.
- **SEC-03 — Medium/P2 operational:** Staging/production secrets, SMTP, TiDB TLS CA, Redis and allowed origins are external environment state and were not inspected. Configuration code validates key settings, but actual host values/live CORS/secret rotation cannot be proven from this checkout.
- **SEC-04 — Low/P3:** No Content-Security-Policy or security-header middleware was identified in `backend/app.py` or Vercel config during source review. Confirm host-level headers and deploy a CSP compatible with Vite/API/image sources.
- No actual credential value was printed or included in this report.

## 11. Performance and code quality

- **PERF-01 — Medium/P2:** Main workspace bundle includes Chart.js and QR scanner dependencies. Current build splits `WorkspacePage` and charts; the QR scanner chunk is still about 368 KB minified (about 108 KB gzip) in the last local build. Lazy-load QR scanner only on the verification route and analyze bundle budget.
- **PERF-02 — Medium/P2:** Fixed first-page fetches and client-side search/pagination increase transfer/DOM cost and hide later records. Adopt server-side pagination.
- **PERF-03 — Low/P3:** Google Fonts are imported remotely in `frontend/src/style.css`; blocked networks fall back to system fonts. Consider self-hosting permitted font files or documenting the fallback and measuring CLS/network impact.
- **CODE-01 — Medium/P2:** `WorkspacePage.jsx` is a large feature module. Break into role/feature files with route-level lazy loading and tests.
- **CODE-02 — Low/P3:** Product image support depends on URL correctness and external availability. Fallback handling exists in the component, but external-image uptime/performance and privacy implications were not verified.
- **Build check:** Vite build passed locally and produced code-split assets; no compiler error. No front-end lint/test script was configured in `package.json`.
- **Dependency check:** `npm audit --offline` reported 0 vulnerabilities from the local npm audit metadata. This is not a fresh online advisory check; network was not used.

## 12. Testing results

| Check | Actual result | Limits |
|---|---|---|
| Focused role/order/delivery suite | **30 passed** (`tests/test_phase2_workflows.py`, `tests/test_api.py`, `tests/test_delivery_inventory.py`) | Local configured test database, not hosted DB. |
| Full backend suite | **89 passed, 4 skipped** (`python -m pytest tests -q -p no:cacheprovider`) | Four skips reported by suite; MySQL tests require a disposable MySQL test URL/service and were not run against TiDB/production. |
| Backend dependency consistency | **Passed:** `pip check` — no broken requirements | Does not assess vulnerabilities. |
| Backend compilation | **Passed:** `compileall` on app/config/models/routes/services | Syntax check only. |
| Frontend production build | **Passed:** `npm run build` (Vite 8.3.8) | No browser interaction/visual QA. |
| npm audit | **0 vulnerabilities** from cached/offline audit data | Not a fresh online audit. |
| `git diff --check` | **Passed** | Working tree has pre-existing/uncommitted code and migration changes; audit did not stage or commit. |
| Bare `pytest -q` from backend root | **Failed collection** due 17 inaccessible temporary pip/pytest directories under backend | Scoped `pytest tests ...` passed; no test source failure is implied by the root-directory collection error. |
| Responsive viewport matrix | **Not run** | No browser automation/screenshots used in this audit. |
| Browser E2E for all roles | **Not run** | E2E scenarios are documentation, not an installed browser test runner. |
| MySQL/TiDB integration + migrations | **Not run against an isolated database in this audit** | Four skips include environment-dependent tests; no destructive or live database action was performed. |
| Live Vercel/Render/TiDB health | **Not checked** | Deployment URLs/account configuration are outside local repository evidence. |

### Practical test checklist

- Authentication: registration, wrong portal, login rate limit, logout/revocation, expired token, password reset with SMTP, inactive account.
- Customer: catalogue, unavailable stock, multiple item cart, address selection, idempotency retry, history after refresh, own-profile/address ownership, cancellation policy.
- Admin: create/update/deactivate product, staff area, new order visibility, assign/unassign, subscription schedule, retry failed route, bill idempotency, payment partial/full/overpay, export.
- Delivery: correct assignment only, route date/area/address, camera permission, valid/expired/replayed QR, failed delivery, history after re-login.
- Database: disposable MySQL 8 migration from empty baseline, migration head/check, rollback/recovery rehearsal, concurrent stock/payment/order requests, duplicate delivery/bill, backup restore.
- Responsive: all 13 target viewports; each role/page; no page overflow; drawer/dock keyboard and touch; modal/table/chart/catalog states; device camera.
- Security: IDOR for customer/order/bill/address/QR, role matrix, SQL injection inputs, XSS/CSP, CORS allowlist, reset enumeration, secret scan, upload/file paths (no general upload feature observed).

## 13. Priority-based improvement roadmap

### P0 — Critical

No confirmed critical application security defect was established by the source-only audit. Production safety remains unverified until staging database/migrations, actual secret/origin settings, backup restore and live health are checked.

### P1 — Essential workflow and data integrity

1. Resolve driverless order state: block checkout without eligible route coverage or make awaiting assignment explicit and operationally monitored.
2. Implement multi-item cart and checkout with saved-address selection, server total/stock validation and idempotency.
3. Standardize pagination and expose page controls for all large lists; ensure no records are silently hidden after the first 100/200/500.
4. Decide and deploy automatic Celery/Redis scheduling, or explicitly gate subscriptions behind reliable manual schedule operations.
5. Verify migrations and transaction/locking behavior on a disposable MySQL 8 database and staging TiDB-compatible DB before claiming launch readiness.
6. Configure and verify SMTP password recovery or clearly disable/reset the recovery entry point until mail works.

### P2 — Responsive design and major UX

1. Run screenshot/browser QA at all requested widths for all three roles; fix measured issues, not speculative breakpoints.
2. Improve mobile navigation labels/touch use and test drawer accessibility.
3. Add a cart-level total/address/date review and clearer awaiting-assignment/failure status messages.
4. Add executable browser E2E runner for the documented three-role journeys.

### P3 — Performance, accessibility, maintainability

1. Move server filtering/search/page controls into shared API-backed table behavior.
2. Collapse per-candidate executive count queries into grouped aggregate queries; profile populated database queries.
3. Split `WorkspacePage.jsx` into feature components and add frontend lint/component tests.
4. Review WCAG contrast, focus order, semantic table labels, scanner alternative, screen-reader chart summaries, and host security headers/CSP.
5. Set up live dependency advisory scans and a bundle-size budget; lazy-load camera scanning only on the QR page.

### P4 — Optional polish

1. Add product image optimization/caching and reliable first-party assets.
2. Refine empty-state illustrations, motion, and visual details after responsive QA.
3. Provide controlled reset/reseed workflow for shared college demo accounts.

## 14. Source-level issue register and acceptance criteria

| ID | Severity | Exact location | Summary | Recommended acceptance |
|---|---|---|---|---|
| UX-01 | High | `frontend/src/pages/WorkspacePage.jsx` — `ProductsPage` | No cart; each product creates an independent order. | Multi-line cart, address/date review, server-priced single idempotent order; all lines/deliveries visible after refresh. |
| FLOW-01 | High | `backend/routes/orders.py` — `_select_delivery_exec`, `create` | Order succeeds with `exec_id=None` when no area driver exists. | Checkout blocks or creates a visible awaiting-assignment state with admin escalation and customer feedback. |
| FLOW-02 | High | `render.yaml`, `backend/tasks.py`, `backend/celery_app.py` | Recurring jobs disabled by default. | Staging worker/beat observed; schedule and billing idempotency/timezone/recovery verified. |
| API-01 | High | `frontend/src/components/ui.jsx` — `DataTable`; `WorkspacePage.jsx` list calls | Client-only paging/search over fixed API page. | Server page controls and filters; records past page 1 accessible. |
| FLOW-03 | Medium | `WorkspacePage.jsx` `ProductsPage`; `backend/routes/orders.py` | Address API exists but checkout UI omits address ID. | User can select only own active saved address; selected route address matches. |
| FLOW-05 | Medium | `backend/routes/auth.py` password reset; SMTP config | Reset cannot complete without SMTP. | Staging email lifecycle verified and non-enumerating. |
| UX-02 / RSP-01 | Medium | `frontend/src/App.jsx`; `frontend/src/style.css` mobile dock | Tiny labels/limited shortcuts; viewport behavior untested. | 320px–430px readable dock, complete accessible menu, no content overlap. |
| DB-01 | High | `backend/migrations/versions/20261120_0002_product_images.py`, `20261121_0003_order_deliveries.py` | Current local migrations are untracked and required by current schema/code. | Intentional reviewed commit and successful staging migration to expected head. |
| PERF-01 | Medium | `frontend/src/pages/WorkspacePage.jsx`; Vite build assets | QR scanner bundle is substantial and should be route-lazy. | Scanner is loaded only on QR route and measured bundle budget passes. |
| SEC-01 | Medium | `frontend/src/api.js`, `frontend/src/auth.jsx` | JWT in sessionStorage is exposed to same-origin JS under XSS. | CSP/XSS review and documented token threat model; cookie migration only with CSRF design. |

## Audit boundary

This report is an evidence-based source and local-check audit, not a certification of production readiness. It did not test the live Vercel URL, Render service, TiDB instance, mobile browsers, backups, secrets, or SMTP/Redis provider state. No code, production data, commits, pushes, or deployments were changed. The current working tree already contains uncommitted source and migration changes; review those before staging or deployment.

## Post-audit implementation update — 2026-11-21

This update records code changes made after the audit baseline above. It does not convert untested or service-dependent items into verified features.

### Implemented in source

- Customer catalogue now supports API-backed search, category filtering and page navigation.
- Customer checkout now has a session-persisted multi-product cart, quantity editing/removal, estimated total, saved-address choice, delivery-date review, and one idempotent combined order submission. Server-calculated prices and stock remain authoritative.
- Orders without an active executive in the selected area remain visible as `AWAITING_ASSIGNMENT`; the customer is told assignment is pending, while admin notification/schedule assignment remain available. Customer and admin order lists expose assignment status.
- Customers may cancel only their own confirmed orders scheduled for a future date, only before any delivery is confirmed. Cancellation skips pending deliveries and restores stock in the same transaction. Other customers and invalid/repeated transitions are rejected.
- Customer, order, subscription and administrator product lists use server-side pagination; customer/order/subscription/product search is sent to the API. Subscription response includes real status counts for the customer overview.
- Mobile role navigation now uses Escape-to-close, focus return, focus containment, and hidden closed-drawer visibility behavior. Dock label sizing and cart layout were refined for small screens.
- `backend/API.md` was updated to document the new pagination, assignment and cancellation contracts.

### Follow-up validation and remaining limitations

- Focused backend tests after cart/order/pagination changes: 22 passed.
- Complete backend suite after implementation: **92 passed, 4 skipped**. All four skips are the MySQL integration tests, each requiring `TEST_DATABASE_URL` for a disposable MySQL 8 service; SQLite success does not validate MySQL locking/migrations.
- Final Vite production build passed after UI and lazy-scanner changes. `pip check` and Python compilation passed. No browser runtime is installed in the workspace, so viewport screenshots at 320–1920px, camera scanning, and actual browser E2E were not run.
- At the audit baseline, no production DB or hosted service was accessed; no push/deployment was performed. A later read-only production check is recorded below.
- Celery/Redis recurring schedule automation, SMTP password-reset delivery, online payments, unbounded delivery-history pagination, and hosting/backup verification remain operational or implementation follow-ups. The application must not be described as production-ready until these are addressed and validated.

## Production verification recheck — 2026-11-21

This is a read-only check of the published app plus local validation. It does not constitute end-to-end release approval.

| Check | Result | Evidence / limitation |
|---|---|---|
| Vercel landing page | Passed | `https://milk-dairy-management-xi.vercel.app/` returned HTTP 200. |
| Render readiness | Passed at check time | `https://milk-dairy-management-72ik.onrender.com/api/health/ready` returned `{"checks":{"database":"ok","schema":"ok"},"status":"ok"}`. |
| Render public products API | Failing on latest probe | It previously returned HTTP 200 with `items: []`; the later check returned HTTP 500 with a generic error. The deployed database revision was not read. A mismatch is plausible because current models require columns in revisions `20261120_0002` and `20261121_0003`, but it is not confirmed. No production records were inserted. |
| Vercel-to-Render CORS preflight | Passed | OPTIONS for `/api/auth/login` allowed the configured Vercel origin and the expected authorization/content-type headers. |
| Backend suite | Passed with skips | 90 passed, 4 skipped in 77.96s after bringing the branch up to date. The four skipped tests require a disposable MySQL `TEST_DATABASE_URL`; no remote/production DB was used. |
| Frontend production build | Passed | Vite 8.3.8 production build completed; QR scanner is a separate lazy chunk (368.51 kB raw, 108.47 kB gzip). |
| Production dependency audit | Passed | `npm audit --omit=dev` reported 0 vulnerabilities. |
| Python environment | Passed | `pip check` reported no broken requirements; `compileall` completed without errors. |
| Browser/responsive check | Incomplete | Edge headless screenshots were captured at a requested 320px output width. Landing hero text still appeared clipped at the right edge, so the mobile fix is not accepted as verified; CSS was adjusted again afterward and requires a reliable viewport rerun. No three-role browser E2E run was performed. |
| Git/deployment alignment | Blocked for release | Feature commit `9b3abf1` was pushed to `copilot/functional-dairyflow-app`. Vercel/Render are configured on `main`; these changes are not live. |

### Release decision

**NO-GO for a production-ready claim.** The hosted API and schema are healthy, but the production catalogue is empty, live customer/admin/delivery workflows were not safely exercised, MySQL integration tests are skipped, and responsive browser evidence is incomplete. The local production build and SQLite suite do not prove the published deployment contains the current work. No production database writes or deployments were performed during this recheck.

### Repository follow-up

The local branch was fast-forwarded to GitHub's `dee83d0` before restoring changes. Shared demo credentials and the demo seeder were excluded to preserve the newer production-only account policy. Feature commit `9b3abf1` was pushed; subsequent fixes for schema readiness, reset links, and sidebar scrolling are under validation. A feature-branch push does not merge to `main` or deploy the app.

## User-reported live issue follow-up — 2026-11-21

- The latest read-only production request to `GET /api/products/` returned HTTP 500. Earlier the same endpoint returned HTTP 200 with no items. Current main-branch models query product description/image fields and delivery order linkage that are introduced by migration revisions `20261120_0002` and `20261121_0003`. The live revision was not queried, so a migration mismatch remains a likely cause rather than a confirmed diagnosis.
- `/api/health/ready` currently checks table presence only on the deployed app. The feature branch now checks required model columns too, so an incomplete schema will be reported as unavailable after that code is deployed.
- Password recovery now uses a one-time link, with its token in the URL fragment rather than a token field. SMTP failure returns the same generic response for known and unknown accounts. No SMTP service is confirmed on Render, so actual delivery remains unverified.
- The left navigation scrollbar indicator is hidden in CSS while the menu remains scrollable when its content exceeds viewport height.
- Revalidated local source: backend **92 passed, 4 MySQL integration tests skipped**, Vite production build passed, migration graph passed (three revisions), `pip check`, compilation, and targeted readiness/reset tests passed. Changes are not applied to Render or production data.

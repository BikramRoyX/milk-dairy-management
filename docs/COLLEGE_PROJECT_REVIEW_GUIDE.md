# College Project Review Guide

**Official project title:** Milk Dairy Management and Home Delivery System  
**Application brand:** Milkroute  
**Academic context:** IGNOU BCA, BCSP-064

## Project introduction

Milkroute is a web application for coordinating the everyday work of a milk dairy and its home-delivery service. It brings customer accounts, product listings, orders, recurring subscriptions, delivery assignments, inventory movements, bills, payment records, complaints, suppliers, and reports into one system.

## Problem statement

Small dairy operations may track customer requests, daily routes, stock, and payments in separate registers or spreadsheets. That makes it harder to keep customer records current, avoid missed or repeated deliveries, reconcile stock, and answer billing questions. The project provides a shared application and database for these workflows, with different access for administrators, customers, and delivery executives.

## Objectives

- Maintain customer, product, subscription, order, delivery, inventory, and billing records in one application.
- Give each user role an appropriate workspace and enforce permissions in the API.
- Support recurring delivery scheduling, delivery status, and QR-based handoff verification.
- Keep payment records and inventory movements traceable.
- Provide operational analytics, downloadable reports, and invoices.
- Make the customer application usable from desktop and mobile browsers.

## Existing and proposed systems

**Existing approach:** Records may be maintained in paper registers or separate files, making updates and reconciliation dependent on manual work.

**Proposed system:** Milkroute provides a React web interface connected to a Flask REST API. The API authenticates users, checks role and ownership permissions, validates requests, and reads or updates relational records through SQLAlchemy. PostgreSQL is the target database for deployment.

## Technology stack

| Layer | Technology |
|---|---|
| User interface | React 18, Vite, Tailwind CSS, React Router, Axios, React Hook Form, Recharts, Lucide React |
| API | Python, Flask, Flask-JWT-Extended, Flask-SQLAlchemy |
| Data access and migrations | SQLAlchemy, Psycopg 3, Flask-Migrate/Alembic |
| Database target | PostgreSQL; Supabase is the planned managed provider |
| Hosting target | Vercel frontend and Render API |
| Delivery scheduling | Admin action and one-shot commands; no external scheduler service |

The repository contains Vercel, Render, and PostgreSQL migration configuration. That configuration is not evidence that a hosted service or database has been deployed. As of this guide, staging URLs and a live deployment have not been verified.

## Public college demonstration

The landing page is public and customer self-registration creates only a `CUSTOMER` account. Admin and delivery accounts are not self-service. For a populated walkthrough, use the isolated reviewer database and the demo accounts below only after the owner has applied the migration, seeded that separate database, and verified login. Do not seed production or use these credentials for real users.

## Architecture

```mermaid
flowchart LR
    Browser[Customer / Admin / Delivery browser]
    React[React + Vite application]
    API[Flask REST API]
    Auth[JWT and role / ownership checks]
    ORM[SQLAlchemy + Psycopg]
    DB[(PostgreSQL / Supabase target)]

    Browser --> React
    React -->|HTTPS JSON requests| API
    API --> Auth
    API --> ORM
    ORM --> DB
```

The frontend only receives public browser configuration such as the API base URL. Database credentials and signing secrets remain on the backend. The backend applies authorization on every protected API route; frontend route guards are only a navigation aid.

## Database design

The SQLAlchemy model set includes:

- **Users and access:** `User`, `CustomerAddress`, `DeliveryExec`, `LoginAttempt`, `RevokedToken`, `PasswordResetToken`
- **Catalog and fulfillment:** `Product`, `Subscription`, `SubscriptionSkip`, `Delivery`, `Order`, `OrderItem`
- **Finance:** `Bill`, `BillLineItem`, `PaymentTransaction`
- **Operations:** `StockMovement`, `StockReceipt`, `Supplier`, `SupplierPurchase`, `SupplierPurchaseItem`
- **Customer service and traceability:** `Complaint`, `Notification`, `AuditLog`

Relationships and constraints connect records such as a subscription to its customer and product, and a delivery to its subscription and assigned executive. Unique constraints and transaction handling are used for operations that must not be duplicated. The PostgreSQL migration baseline is intentionally for an empty database; converting existing MySQL production data requires a separately planned migration.

## Main modules

1. **Authentication:** customer registration, login, logout, password hashing, JWT access tokens, password-reset flow, and account status checks.
2. **Customers:** profile and address data, customer listings, and customer-owned history.
3. **Products:** category, unit, price, availability, and public active-product listing.
4. **Orders and subscriptions:** order creation and recurring delivery plans, including pause/skip/date handling.
5. **Deliveries:** daily schedule, assignment, status updates, QR handoff verification, and exceptions.
6. **Inventory and suppliers:** stock adjustments and receipts recorded in a movement ledger.
7. **Billing and payments:** itemized bills, invoice output, payment history, and balances. Payment records are not online payment processing.
8. **Complaints and notifications:** customer service requests and persisted in-app updates.
9. **Analytics and reports:** summaries and CSV/XLSX/PDF exports derived from application records.

## Security overview

- Passwords are hashed using bcrypt.
- JWTs are checked by the backend; logout/revocation and account-version checks invalidate access.
- Role and record-ownership checks run in API handlers.
- ORM-bound queries and input validation are used for database access.
- QR delivery credentials expire and are tied to a specific delivery.
- Secrets and database URLs are supplied through server-side environment variables.
- Production CORS is intended to allow the exact deployed frontend origin.

These controls still require runtime security and PostgreSQL integration tests before a release claim. See [SECURITY_REVIEW.md](SECURITY_REVIEW.md), [TEST_REPORT.md](TEST_REPORT.md), and [KNOWN_ISSUES.md](KNOWN_ISSUES.md) for current evidence and gaps.

## Demonstration preparation

### Before the review

1. Use a local disposable database or a dedicated isolated staging database with synthetic data. Never seed or test against production data.
2. Apply the PostgreSQL migration and verify backend readiness before starting a demonstration.
3. Configure strong, unique backend secrets and an exact frontend origin. Do not put database credentials in Vercel variables.
4. Configure `VITE_API_URL` to the reachable API base ending in `/api` for the frontend environment.
5. Verify the public product catalog, registration, login, role access, and a complete demo workflow in the target environment.
6. Keep a separate customer account available for faculty to register or use. A public registration creates a customer account; it does not grant admin privileges.

### Seeded demo accounts

The optional seed script creates synthetic records and shared demo credentials listed in the repository [README](../README.md#college-review-site-and-demo-accounts). They work only after the owner has seeded the separate review database and configured the frontend's review API. `backend/seed.py` requires explicit opt-in, refuses production, and does not create tables. The accounts are editable by reviewers; do not use them on a real-user database.

### 5–10 minute walkthrough

1. **Landing page (30 seconds):** explain the product purpose, role-based access, and live product catalog. The catalog is fetched from the API; an empty catalog is shown as empty rather than filled with invented stock.
2. **Customer path (2 minutes):** register a customer account or sign in; browse products; place an order or start a subscription; review delivery schedule, invoices, payment records, and complaints.
3. **Admin path (3 minutes):** sign in using the isolated demo admin account; show customer/product records, subscription schedule, delivery assignment, inventory, billing, and a report.
4. **Delivery path (1–2 minutes):** sign in as a demo delivery executive; open assigned work; verify a delivery QR and show status/history.
5. **Security and design (1 minute):** explain that the API enforces role checks, JWTs protect requests, and database records are not supplied by frontend mock statistics.
6. **Wrap up (30 seconds):** discuss the current limitations and possible future improvements.

Do not promise workflows that have not been exercised in the actual review environment. Keep a separate demo browser profile or sign out between roles.

## Screenshot checklist

No presentation screenshots are included because a production build and verified live deployment are not currently available. Capture real screenshots after the deployment and workflow checks succeed; do not use fabricated data or this document's illustrative layout as application evidence.

- `docs/screenshots/landing-desktop.png` — public landing page and database-backed catalog.
- `docs/screenshots/landing-mobile.png` — narrow/mobile landing page and navigation.
- `docs/screenshots/customer-workspace.png` — customer home and subscription/delivery summary.
- `docs/screenshots/admin-workspace.png` — admin overview with populated demo records.
- `docs/screenshots/delivery-workspace.png` — assigned delivery list and QR workflow.
- `docs/screenshots/report-export.png` — actual report view or downloaded export.

## Deployment architecture and current status

The intended architecture is Vercel for the static React frontend, Render for the Flask API, and Supabase PostgreSQL for application data. Environment examples and provider configuration are in the repository. No deployment URLs are recorded here because none have been verified. The PostgreSQL baseline and new integration tests have not yet run locally: the current Windows environment blocks pip wheel extraction and has no local PostgreSQL server. See [DEPLOYMENT.md](DEPLOYMENT.md) and [STAGING_VERIFICATION.md](STAGING_VERIFICATION.md).

## Known limitations to state during review

- The user reports `npm.cmd ci` completed under Node 26/npm 11; the install output reported 17 vulnerabilities, while a follow-up audit in the Codex shell reported 0. Reconcile that difference and run `npm.cmd run build` in normal PowerShell; the Codex build attempt was blocked by esbuild `spawn EPERM`.
- Backend dependency setup is blocked by Windows temporary-directory write restrictions; the available interpreter is Python 3.13.14 while the repository documents Python 3.11 for local development.
- PostgreSQL migration execution and PostgreSQL transaction/concurrency tests are not yet verified in this environment.
- No staging or production service URL has been verified.
- Automated browser E2E coverage is not configured; role scenarios require actual execution before review.
- Email delivery depends on optional SMTP configuration; otherwise password-reset email cannot be delivered.
- Payment records document payments received; the application does not collect online payments through a gateway.
- Existing MySQL data is not automatically converted by the fresh-database PostgreSQL baseline.

The truthful presentation status is **NOT READY FOR VERIFIED LIVE REVIEW** until the database, frontend build, backend tests, and deployed workflows have been checked in the chosen review environment.

## Future scope

- Complete a reviewed migration of any retained legacy data.
- Add automated browser E2E tests for all three roles and responsive breakpoints.
- Add a real payment gateway only after provider approval and tested reconciliation.
- Add delivery route optimization, richer customer notifications, and localized customer-facing content.
- Conduct a staging backup/restore drill and verify operational monitoring.

## Viva questions and short answers

1. **Why use a web application for dairy management?** It gives customers and staff shared, current records while keeping each role's actions in one place.
2. **Why Flask?** It provides a small Python REST API that can expose the project modules without coupling the browser to database access.
3. **Why PostgreSQL?** It is a relational database with transactions and constraints suited to connected customer, order, delivery, stock, and billing data.
4. **What does SQLAlchemy do?** It maps Python models to relational tables and provides database queries and transaction management.
5. **How are passwords protected?** The API stores bcrypt hashes instead of plaintext passwords.
6. **What is JWT used for?** A signed, expiring token authenticates API requests; the API still checks the user's role and record ownership.
7. **How is customer privacy enforced?** Protected routes check both role and ownership on the server, so changing a URL or request ID is not sufficient to access another customer's records.
8. **How does QR delivery verification work?** A short-lived signed delivery credential is associated with the scheduled delivery and checked by the API when confirming handoff.
9. **How is duplicate work limited?** Database uniqueness rules and idempotent service operations prevent repeated delivery, billing, or payment actions where applicable.
10. **How is inventory tracked?** Stock changes are recorded as movements so the current quantity can be reconciled with additions, deductions, and adjustments.
11. **Does a payment record mean a payment was processed online?** No. It records a payment received; no gateway collection is configured.
12. **Why separate Vercel, Render, and Supabase?** They host the static UI, Python API, and managed relational database as separate services with separate configuration and secrets.
13. **What is a migration?** A versioned database change that creates or changes schema in a repeatable, reviewable way.
14. **What are the main current limitations?** The PostgreSQL migration and integration tests, browser E2E tests, and live deployment have not yet been verified in this environment.
15. **What would you improve next?** Validate PostgreSQL on an isolated test database, automate role-based browser workflows, complete staging deployment, and run recovery tests before a production release.

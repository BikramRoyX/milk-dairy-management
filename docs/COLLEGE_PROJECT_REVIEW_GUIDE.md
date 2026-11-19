# Milk Dairy Management and Home Delivery System — College Review Guide

This guide supports a review of the IGNOU BCA BCSP-064 project. The official title is **Milk Dairy Management and Home Delivery System**; Milkroute is the application brand.

## Demonstration sequence

1. Open the public landing page and describe the React/Vite frontend, Flask API, MySQL 8 database requirement, and GitHub + Vercel + Render hosting. TiDB Cloud Starter is MySQL-compatible, but it is not MySQL 8 itself.
2. Demonstrate admin, customer, and delivery-executive roles only after confirming the selected staging API and synthetic demo accounts are available.
3. Show transactions only when their effect is visible in the application/database: customer, product, order/subscription, delivery, inventory, bill/payment record, complaint, or report.
4. Explain accurately that a recorded payment is not online collection, and that delivery/billing commands are manual unless an external scheduler is separately configured.
5. Disclose the current validation state from [TEST_REPORT.md](TEST_REPORT.md). Do not present a local source change, deployment template, or seeded account as proof a live workflow works.

## Demo accounts

When (and only when) the isolated review database has been safely seeded, the optional login shortcuts use:

- Admin: `admin@example.test` / `DemoAdmin!234`
- Delivery executive: `executive1@example.test` / `DemoExec!1234`
- Customer: `customer1@example.test` / `DemoCustomer!234`

The seed also creates `executive2@example.test` / `DemoExec!2234` and `customer1@example.test` through `customer10@example.test`, each using `DemoCustomer!234`. These are fictional demo credentials, not production credentials. Never seed a production database. Enable `VITE_REVIEW_DEMO=true` only when the configured API points to an isolated demo database.

## Current evidence to disclose

See `TEST_REPORT.md` for the latest exact validation evidence. The deployment must not be called complete until the Render API and TiDB/MySQL review database are connected, the MySQL migration/integration workflow passes, and role workflows are verified against the live review service.

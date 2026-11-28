# Milk Dairy Management and Home Delivery System — College Review Guide

This guide supports a review of the IGNOU BCA BCSP-064 project. The official title is **Milk Dairy Management and Home Delivery System**; Milkroute is the application brand.

## Demonstration sequence

1. Open the public landing page and describe the React/Vite frontend, Flask API, MySQL 8 database requirement, and GitHub + Vercel + Render hosting. TiDB Cloud Starter is MySQL-compatible, but it is not MySQL 8 itself.
2. Demonstrate the customer role by registering an account in a separate staging environment. An approved administrator can self-register with the private `ADMIN_REGISTRATION_KEY` when enabled; delivery-executive accounts must be created by an administrator.
3. Show transactions only when their effect is visible in the application/database: customer, product, order/subscription, delivery, inventory, bill/payment record, complaint, or report.
4. Explain accurately that a recorded payment is not online collection, and that delivery/billing commands are manual unless an external scheduler is separately configured.
5. Disclose the current validation state from [TEST_REPORT.md](TEST_REPORT.md). Do not present a local source change, deployment template, or seeded account as proof a live workflow works.

## Account access

The public login page has no shared demo accounts or prefilled credentials. Customers may register; approved administrators may register only when the private `ADMIN_REGISTRATION_KEY` is configured; delivery accounts must be provisioned by an authorized administrator. Do not publish or reuse real customer credentials for a project demonstration.

## Current evidence to disclose

See `TEST_REPORT.md` for the latest exact validation evidence. The deployment must not be called complete until the Render API and production TiDB/MySQL database are connected, the MySQL migration/integration workflow passes, and role workflows are verified in staging.

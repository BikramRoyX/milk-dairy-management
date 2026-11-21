# MilkRoute end-to-end scenarios

These scenarios verify the browser application against a disposable development database and the Flask API. Do not use a production database. Prepare one account for each role (`ADMIN`, `CUSTOMER`, `DELIVERY`) and seed only disposable test records using the development seed command or the UI. Set `VITE_API_URL` to the test API before starting Vite.

## Admin

1. Sign in as ADMIN. Confirm `/admin/overview` loads actual analytics data or a genuine empty state, and that the customer, product, order, inventory, delivery, billing, complaint, supplier and report pages load without mock records.
2. Create a product, update its price, and deactivate/reactivate it. Confirm each table refreshes and that the product API rejects the same writes when called as CUSTOMER or DELIVERY.
3. Restock that product, check the inventory movement ledger and low-stock report, then create a supplier purchase. Confirm the listed stock reflects both movements and retrying a purchase with the same idempotency key does not receive stock twice.
4. Register/sign in as the test customer and place an order. As ADMIN, confirm it appears in the orders table; fulfil it and verify the customer sees the changed status. Confirm cancellation restores stock at most once.
5. Create a subscription for the test customer, pause/resume/cancel it, change its quantity, and generate a monthly bill. Repeat bill generation for the same month and confirm it does not create duplicate invoices. Record a payment and verify the balance updates.
6. Assign a pending delivery to the matching-area delivery executive, assign a complaint, update its status/resolution, and download sales, customer, billing, inventory and delivery reports. Confirm invalid assignment, report parameters and status transitions produce readable API errors.

## Customer

1. Register a customer and sign in. Confirm the customer dashboard, profile and product catalogue use API data. Attempt to open `/admin/overview` and `/delivery/today`; the browser must return to the customer's own workspace.
2. Add/edit/set-default/remove a saved address. Submit invalid values and confirm inline or toast validation; confirm the default address cannot be removed.
3. Add at least two products to the cart, change a quantity, remove an item, select a saved address/date, and place one combined order. Confirm line items, server total, and deliveries appear after refresh. Test insufficient stock and duplicate submit behavior.
4. Place daily, weekly and monthly subscriptions. Confirm the order and subscriptions appear in history. Pause/resume, change quantity, skip a delivery and cancel a subscription; confirm each change after refreshing.
5. Open the delivery schedule, download a pending delivery QR, view invoices and download an invoice PDF. Confirm payment history is scoped to this customer.
6. Cancel a future undelivered order, then try an order scheduled today and another customer's order; only the permitted cancellation should succeed and stock should be restored once.
7. Submit a complaint. Sign in as ADMIN to assign and resolve it, then sign back in as the customer to rate it. Confirm customer A cannot open customer B's order, invoice, delivery QR, address, or complaint by changing an ID in the API request.
8. Read one notification and use mark-all-read. Confirm the backend returns only this customer's notifications.

## Delivery executive

1. Sign in as DELIVERY. Confirm today's route contains only assigned deliveries. Attempt `/admin/customers`, `/customers/me`, `/orders/mine` and another executive's delivery IDs; the API must deny cross-role and cross-user reads.
2. Scan a pending customer's QR and confirm delivery. Confirm the delivery moves to history and a second submission is rejected as replay. Test the manual ID/hash form with an invalid, expired, already-used, and unassigned code; none may mark a delivery complete.
3. Report a pending delivery exception with a reason. Confirm it leaves the pending route and appears in delivery history; a second failure submission must not create another exception.
4. Confirm an executive cannot assign deliveries or retrieve customer/payment reports even by direct API request.

## Shared auth, loading, and duplicate checks

1. Disable the API and load each workspace page. Confirm loading resolves to a retryable error state; restore the API and retry. Use an account with no records and confirm empty states render without fabricated values.
2. Submit a form with invalid fields and confirm the message is understandable. Simulate a `403` and confirm the session remains active. Revoke/expire the current token, make a protected request, and confirm credentials are cleared and the app returns to sign-in.
3. Double-click order, subscription, payment, restock, purchase, complaint and delivery actions during the pending request. Confirm UI busy guards and server idempotency/state constraints prevent repeated writes where the API supports it.
4. As each role, attempt all other-role URLs and protected API paths directly. Confirm frontend guards redirect and the server independently enforces role and ownership restrictions.

Record browser, account role, database reset/seed revision, API commit, outcome and any failed step for each run. These scenarios are a runbook; they are not represented as passing until executed against the disposable API and browser.

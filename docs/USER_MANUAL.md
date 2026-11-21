# MilkRoute User Manual

**Application:** MilkRoute — Milk Dairy Management and Home Delivery System

## Access and sign-in

Open the frontend URL supplied by your administrator and choose **Login**. Enter the email and password associated with your account. The API assigns access by account role: `ADMIN`, `CUSTOMER`, or `DELIVERY`. The dashboard only displays the navigation for that role; the API also checks permissions. If login fails, verify the email/password with the administrator. Do not share access tokens or passwords.

Choose **Sign out** in the user panel to revoke the current session. If the session expires, sign in again. Password reset is available through the reset request/confirmation API when the administrator has configured email delivery; contact the administrator if email reset is unavailable.

## Customer portal

Use the left navigation:

- **Home:** view the customer workspace summary.
- **Browse products:** search/filter the live catalogue, add multiple products to the session cart, adjust quantities, choose one of your saved addresses and a delivery date, review the estimated total, and submit one combined order. The server rechecks availability and calculates the final amount. The cart is kept in the current browser tab until sign-out or successful checkout.
- **My subscriptions:** create a daily, weekly or monthly plan, select a product and quantity, and manage pause, resume, skip or cancellation actions where offered.
- **Delivery schedule:** view deliveries associated with your account. A pending delivery may have a QR image available for the assigned delivery executive to scan.
- **Order history:** view orders, delivery assignment, amount and status. You may cancel your own confirmed order before its scheduled delivery date if no line has already been delivered; stock is returned by the backend transaction. Orders awaiting a driver show an **Awaiting driver** state while the dairy assigns an executive.
- **Invoices:** view bills and open or download an invoice PDF.
- **Payments:** review payment records. A payment record is not proof of an online card/bank collection; MilkRoute's current payment endpoint records manual payments entered by an administrator.
- **Complaints:** submit an issue and review its status. A rating can be submitted after resolution when available.
- **Profile:** update your personal details and addresses. Use only addresses where you can receive deliveries.

The backend uses idempotency keys for order submissions, so wait for the result before retrying after a network interruption. If a request fails, review the displayed error and contact the administrator before submitting a duplicate transaction.

## Delivery executive portal

- **Daily overview / Assigned deliveries:** review deliveries assigned to your account for the business date and open the customer/delivery address for the assigned stop.
- **QR verification:** scan the customer's current QR code for the matching delivery. A code may expire, be for another date, or already have been used; ask the administrator to resolve an invalid assignment or expired code.
- **Failed delivery:** report an exception with a reason when the delivery cannot be completed. Do not mark a delivery complete without verifying the correct QR.
- **Delivery history:** review completed and exception deliveries assigned to you.

Only deliver to the address displayed for the assigned order. Do not disclose customer details or retain QR images.

## Common errors

- **Sign-in rejected:** recheck credentials; repeated attempts may be rate-limited.
- **Forbidden:** your role or ownership does not allow the requested record. Contact an administrator if your assignment is wrong.
- **Conflict / already processed:** the order, payment, inventory action or QR was already processed or its state changed. Refresh before retrying.
- **Expired QR:** request a current delivery QR through the customer/admin workflow.
- **Service unavailable:** the API or database may be down. Do not repeatedly submit payments or inventory actions; contact support.

## Availability note

This manual describes functions present in the code. The release audit did not have a working deployed environment to verify the screens or workflows. Refer to [FINAL_RELEASE_REPORT.md](FINAL_RELEASE_REPORT.md) before relying on the application for production operations.

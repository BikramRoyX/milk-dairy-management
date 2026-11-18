# MilkRoute REST API inventory

Base path: `/api`. JSON endpoints use `Content-Type: application/json`. Protected endpoints require `Authorization: Bearer <access_token>`. Roles are enforced by the API. `ADMIN`, `CUSTOMER`, and `DELIVERY` are the role claim values. Pagination uses `page` and `per_page` (maximum 100) where noted. Monetary and decimal values are serialized as strings to avoid floating point rounding.

## Authentication and staff

| Method | Path | Access | Request / result |
|---|---|---|---|
| POST | `/auth/register` | Public, IP rate limited | `{name,email,password,phone,address,area}`; creates a customer and default address. Returns 429 with `Retry-After` after the configured attempt limit. |
| POST | `/auth/login` | Public, rate limited | `{email,password}`; returns access token and user. |
| POST | `/auth/logout` | Any signed-in role | Revokes current JWT; later use is rejected. |
| POST | `/auth/password-reset/request` | Public, IP rate limited | `{email}`; generic response prevents account enumeration. Sends one-time token only when SMTP is configured. |
| POST | `/auth/password-reset/confirm` | Public | `{token,password}`; consumes unexpired reset token and invalidates existing JWTs. |
| POST | `/auth/staff` | ADMIN | Creates DELIVERY user and delivery-executive profile. Requires `{name,email,password,phone,address,area,assigned_area}`; optional `vehicle_number`. |
| GET | `/auth/staff` | ADMIN | Lists delivery executives and active status. |
| PATCH | `/auth/staff/{user_id}` | ADMIN | Updates `assigned_area`, `vehicle_number`, and/or `is_active`; deactivation invalidates tokens. |

## Customers and addresses

| Method | Path | Access | Request / result |
|---|---|---|---|
| GET | `/customers` | ADMIN | Search `q`, paginate; customer list. |
| POST | `/customers` | ADMIN | Creates customer plus default address. Requires registration fields. |
| GET | `/customers/{user_id}` | ADMIN | Customer profile and addresses. |
| PATCH | `/customers/{user_id}` | ADMIN | Updates profile and `is_active`; deactivation invalidates tokens. |
| GET | `/customers/me` | CUSTOMER | Own profile and active addresses. |
| PUT | `/customers/me` | CUSTOMER | Updates own name, phone, area, address. |
| GET | `/customers/me/addresses` | CUSTOMER | Own active addresses. |
| POST | `/customers/me/addresses` | CUSTOMER | Creates `{label,address,area,phone,is_default?}`. |
| PATCH | `/customers/me/addresses/{address_id}` | CUSTOMER | Updates own address fields/default status. |
| DELETE | `/customers/me/addresses/{address_id}` | CUSTOMER | Deactivates a non-default address. |

## Products, orders, and subscriptions

| Method | Path | Access | Request / result |
|---|---|---|---|
| GET | `/products` | Public | Search `q`, filter `category`, paginate; active products. Returns public availability, not exact stock or reorder quantities. |
| GET | `/products/categories` | Public | Available category names. |
| GET | `/products/{product_id}` | Public | Active product details without exact stock or reorder quantities. |
| GET | `/products/all` | ADMIN | Includes inactive products and exact inventory quantities. |
| POST | `/products` | ADMIN | Creates `{name,price_per_unit,unit,category,stock_qty?,reorder_level?}`. Initial stock is ledgered. |
| PUT | `/products/{product_id}` | ADMIN | Updates core product fields; use inventory endpoints for stock. |
| PATCH | `/products/{product_id}` | ADMIN | Partial product update; supports `is_active`. |
| DELETE | `/products/{product_id}` | ADMIN | Deactivates product. |
| POST | `/orders` | CUSTOMER | Requires `Idempotency-Key`; `{items:[{product_id,quantity}],address_id?}`. Prices, totals, and stock deductions are server-side and transactional. |
| GET | `/orders/mine` | CUSTOMER | Own order history, paginated. |
| GET | `/orders/{order_id}` | CUSTOMER owner / ADMIN | Order details; customer ownership is checked server-side. |
| GET | `/orders` | ADMIN | All orders, paginated. |
| PATCH | `/orders/{order_id}/status` | ADMIN | `{status:"FULFILLED"|"CANCELLED"}`; cancellation reverses stock once. |
| POST | `/subscriptions` | CUSTOMER | `{product_id,quantity,plan_type,start_date?,end_date?}`; plan is `DAILY`, `WEEKLY`, or `MONTHLY`. |
| GET | `/subscriptions/mine` | CUSTOMER | Own subscriptions. |
| GET | `/subscriptions/all` | ADMIN | Up to 500 subscriptions. |
| PATCH | `/subscriptions/{sub_id}` | Owner / ADMIN | Updates quantity, plan, end date; only ADMIN may change `unit_price`. |
| PATCH | `/subscriptions/{sub_id}/pause` | Owner / ADMIN | Pauses ACTIVE subscription and invalidates already generated pending deliveries from the business date onward. |
| PATCH | `/subscriptions/{sub_id}/resume` | Owner / ADMIN | Resumes PAUSED subscription. |
| PATCH | `/subscriptions/{sub_id}/cancel` | Owner / ADMIN | Cancels ACTIVE or PAUSED subscription. |
| POST | `/subscriptions/{sub_id}/skip` | Owner | `{date,reason?}`; skips one scheduled date. |

Admins generate deliveries through `POST /deliveries/generate` or the one-shot `python tasks.py schedule` command. Monthly billing is triggered through the admin API or `python tasks.py billing --month MM --year YYYY`. No background scheduler is configured. Monthly plans clamp start dates to month end (for example, a start on the 31st is due on the last day in shorter months). Schedule generation is retry-safe and closes older unconfirmed pending deliveries as `EXPIRED` with a missed-delivery reason and customer notification.

## Deliveries

| Method | Path | Access | Request / result |
|---|---|---|---|
| GET | `/deliveries/today` | DELIVERY | Assigned deliveries for current Asia/Kolkata business date. |
| GET | `/deliveries/history` | DELIVERY | Up to 500 assigned completed and exception deliveries, newest first; includes assigned executive and confirmation time. |
| GET | `/deliveries/mine` | CUSTOMER | Own delivery history. |
| GET | `/deliveries/{delivery_id}/qr.png` | CUSTOMER owner | PNG containing signed, expiring QR payload for a pending delivery. |
| POST | `/deliveries/verify` | DELIVERY, assigned executive only | `{delivery_id,hash}`; checks expiry/signature/replay, records UTC confirmation time and actor audit, notifies the customer, and deducts stock atomically. New QR signatures include customer, subscription, delivery, and scheduled date. |
| POST | `/deliveries/{delivery_id}/fail` | Assigned DELIVERY | `{reason}`; records a delivery exception. |
| POST | `/deliveries/generate` | ADMIN | Optional `{date:"YYYY-MM-DD"}`; defaults to tomorrow and generates an idempotent schedule for a date from today through 60 days ahead. |
| GET | `/deliveries/schedule` | ADMIN | Daily schedule; optional ISO `date`. |
| PATCH | `/deliveries/{delivery_id}/assignment` | ADMIN | `{exec_id}`; executive area must match customer area. |

## Billing and payments

| Method | Path | Access | Request / result |
|---|---|---|---|
| POST | `/bills/generate` | ADMIN | `{month,year}`; creates one itemized invoice per eligible customer; unique user/month/year constraint prevents duplicates. |
| GET | `/bills` | ADMIN | Bills, paginated. |
| GET | `/bills/mine` | CUSTOMER | Own bills with line items and payment history. |
| GET | `/bills/{bill_id}` | Owner / ADMIN | Invoice details with ownership check. |
| GET | `/bills/{bill_id}/pdf` | Owner / ADMIN | Download PDF invoice. |
| GET | `/bills/payments/mine` | CUSTOMER | Own payment transaction history. |
| POST | `/bills/{bill_id}/payment` | ADMIN | Requires `Idempotency-Key`; `{amount,method?,reference?}`. Rejects overpayment and updates balance transactionally. |

## Inventory and suppliers

| Method | Path | Access | Request / result |
|---|---|---|---|
| GET | `/inventory/low-stock` | ADMIN | Active products at/below reorder level. |
| GET | `/inventory/movements` | ADMIN | Stock ledger, paginated; optional `product_id`. |
| POST | `/inventory/{product_id}/restock` | ADMIN | Requires `Idempotency-Key`; `{quantity}`; increases stock and records movement. |
| POST | `/inventory/{product_id}/adjust` | ADMIN | Requires `Idempotency-Key`; `{quantity_delta,reason}`; signed adjustment and ledger row. |
| POST | `/inventory/{product_id}/receive` | ADMIN | Requires `Idempotency-Key`; `{supplier_id,quantity,unit_cost}`; receipt and stock update. |
| GET | `/suppliers` | ADMIN | Active supplier list. |
| POST | `/suppliers` | ADMIN | `{name,phone,address?}`. |
| PUT | `/suppliers/{supplier_id}` | ADMIN | Updates supplier fields. |
| DELETE | `/suppliers/{supplier_id}` | ADMIN | Deactivates supplier. |
| POST | `/suppliers/{supplier_id}/purchases` | ADMIN | Requires `Idempotency-Key`; `{items:[{product_id,quantity,unit_cost}]}` atomically records purchase, receipts, and stock movements. |
| GET | `/suppliers/{supplier_id}/purchases` | ADMIN | Up to 250 recent purchases with items. |

## Complaints, notifications, analytics and reports

| Method | Path | Access | Request / result |
|---|---|---|---|
| POST | `/complaints` | CUSTOMER | `{subject,description}`. |
| GET | `/complaints/mine` | CUSTOMER | Own complaints. |
| GET | `/complaints` | ADMIN | Complaint queue with optional status filter. |
| PATCH | `/complaints/{complaint_id}/assignment` | ADMIN | Assigns to active staff user or clears assignment. |
| PATCH | `/complaints/{complaint_id}/status` | ADMIN | Updates status and resolution notes. |
| POST | `/complaints/{complaint_id}/rating` | CUSTOMER owner | `{rating:1..5}` after resolution; one rating only. |
| GET | `/notifications/mine` | Signed-in user | Own notifications, paginated; optional `unread=true`. |
| PATCH | `/notifications/{notification_id}/read` | Signed-in owner | Marks own notification read. |
| POST | `/notifications/read-all` | Signed-in user | Marks own unread notifications read. |
| GET | `/analytics/summary` | ADMIN | Billing collections, delivery success, sales by product/area, customer growth, complaint rating. |
| GET | `/reports/delivery-schedule` | ADMIN | Daily PDF (default) or CSV (`format=pdf|csv`); optional ISO `date`. |
| GET | `/reports/inventory` | ADMIN | Inventory CSV or XLSX (`format=csv|xlsx`, default XLSX). |
| GET | `/reports/complaints` | ADMIN | Complaint CSV or XLSX. |
| GET | `/reports/sales` | ADMIN | Sales CSV or XLSX; optional ISO `date` uses Asia/Kolkata business date boundaries. |
| GET | `/reports/customers` | ADMIN | Customer CSV or XLSX. |
| GET | `/reports/billing` | ADMIN | Billing/paid/outstanding CSV or XLSX. |
| GET | `/reports/monthly-revenue` | ADMIN | Monthly billed, collected, and outstanding totals as CSV or XLSX. |
| GET | `/reports/pending-payments` | ADMIN | Bills with positive outstanding balance as CSV or XLSX. |
| GET | `/reports/inventory-movements` | ADMIN | Stock ledger with optional `start_date` and `end_date` as CSV or XLSX. |
| GET | `/reports/delivery-performance` | ADMIN | Per-day delivered, failed/expired, pending, skipped, and completion rate; optional date range; CSV or XLSX. |
| GET | `/reports/customer-growth` | ADMIN | New customer accounts by Asia/Kolkata business month as CSV or XLSX. |
| GET | `/health` | Public | Process health response; does not claim database readiness. |

## Common errors and current policy

Invalid input returns 400; missing resources return 404; role/ownership failures return 403; conflicting state, stock, duplicate, or replay requests return 409; expired QR tokens return 410; unauthenticated requests are rejected by JWT middleware. Unexpected exceptions are logged server-side and return a generic 500 response.

Tax and discounts are represented on orders and bills but currently remain zero because the approved synopsis does not specify rates or discount rules. Payments are manual transaction records only; they do not collect money and no payment gateway is connected. In-app notifications are written in the same database transaction as their business event. Optional email notifications are disabled by default; configure SMTP and set `EMAIL_NOTIFICATIONS_ENABLED=true` to enable best-effort email after the transaction commits. Admins generate delivery schedules from the dashboard or one-shot command; no automatic worker/scheduler is configured.

# MilkRoute REST API inventory

Base path: `/api`. JSON endpoints use `Content-Type: application/json`. Protected endpoints require `Authorization: Bearer <access_token>`. Roles are enforced by the API. `ADMIN`, `CUSTOMER`, and `DELIVERY` are the role claim values. Pagination uses `page` and `per_page` (maximum 100) where noted. Monetary and decimal values are serialized as strings to avoid floating point rounding.

## Authentication and staff

| Method | Path | Access | Request / result |
|---|---|---|---|
| POST | `/auth/register` | Public, rate limited | `{name,email,password,phone,address,area,role,business_name?,admin_registration_key?}`; role defaults to `CUSTOMER`. Customers receive a default address. `ADMIN` registration requires `business_name` (1–120 characters) and a unique private `ADMIN_REGISTRATION_KEY` (at least 32 characters) sent as `admin_registration_key`; it returns `503` if the server key is missing/invalid and `403` for an incorrect key. The admin's business name and service area (`area`) are returned at login and shown on Admin Overview. `DELIVERY` registration is rejected; administrators create delivery accounts through `/auth/staff`. |
| POST | `/auth/login` | Public, rate limited | `{email,password,portal?}`; optional `portal` is `ADMIN`, `CUSTOMER`, or `DELIVERY` and must match the account role. Returns access token and user only for matching credentials/portal. Omitting `portal` preserves API-client compatibility. |
| POST | `/auth/logout` | Any signed-in role | Revokes current JWT; later use is rejected. |
| POST | `/auth/password-reset/request` | Public | `{email}`; generic response prevents account enumeration. When SMTP is configured, sends a one-time link to the frontend; the link displays the account email and opens the new-password form. |
| POST | `/auth/password-reset/confirm` | Public | `{token,password}`; frontend reads the one-time token from the link fragment and submits it automatically. Consumes the token and invalidates existing JWTs. |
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
| GET | `/products` | Public | Search `q`, filter `category`, paginate; active products. |
| GET | `/products/categories` | Public | Available category names. |
| GET | `/products/{product_id}` | Public | Active product details. |
| GET | `/products/all` | ADMIN | Includes inactive products. |
| GET | `/products/manage` | ADMIN | Paginated product management list; supports `page`, `per_page` (maximum 100), and `q` across product name/category. |
| POST | `/products` | ADMIN | Creates `{name,description?,image_url?,price_per_unit,unit,category,stock_qty?,reorder_level?}`. `image_url` must be a public HTTPS URL or a safe local `/products/...` asset path; initial stock is ledgered. |
| PUT | `/products/{product_id}` | ADMIN | Updates product details including description and image URL; use inventory endpoints for stock. |
| PATCH | `/products/{product_id}` | ADMIN | Partial product update; supports `is_active`. |
| DELETE | `/products/{product_id}` | ADMIN | Deactivates product. |
| POST | `/orders` | CUSTOMER | Requires `Idempotency-Key`; `{items:[{product_id,quantity}],address_id?}`. Prices, totals, and stock deductions are server-side and transactional. |
| GET | `/orders/mine` | CUSTOMER | Own order history, paginated; supports `q` and `status` filters. |
| GET | `/orders/{order_id}` | CUSTOMER owner / ADMIN | Order details; customer ownership is checked server-side. |
| GET | `/orders` | ADMIN | All orders, paginated; supports customer/status/order ID `q` and `status` filters. |
| PATCH | `/orders/{order_id}/status` | ADMIN; owning CUSTOMER may cancel own future order | `{status:"FULFILLED"|"CANCELLED"}`; only admins can fulfill. Customer cancellation is allowed only before the scheduled delivery date and when no order line has been delivered; cancellation skips pending deliveries and reverses stock once. |

Order responses include `assignment_status` (`ASSIGNED` or `AWAITING_ASSIGNMENT`). If no active executive covers the selected delivery area, checkout still records the order and notifies the customer/admin that assignment is pending; an administrator must assign the delivery before the route can be completed.
| POST | `/subscriptions` | CUSTOMER | `{product_id,quantity,plan_type,start_date?,end_date?}`; plan is `DAILY`, `WEEKLY`, or `MONTHLY`. |
| GET | `/subscriptions/mine` | CUSTOMER | Own subscriptions, paginated; supports product/status `q` and `status` filters; includes status counts. |
| GET | `/subscriptions/all` | ADMIN | All subscriptions, paginated; supports customer/product/status `q` and `status` filters. |
| PATCH | `/subscriptions/{sub_id}` | Owner / ADMIN | Updates quantity, plan, end date; only ADMIN may change `unit_price`. |
| PATCH | `/subscriptions/{sub_id}/pause` | Owner / ADMIN | Pauses ACTIVE subscription and invalidates already generated pending deliveries from the business date onward. |
| PATCH | `/subscriptions/{sub_id}/resume` | Owner / ADMIN | Resumes PAUSED subscription. |
| PATCH | `/subscriptions/{sub_id}/cancel` | Owner / ADMIN | Cancels ACTIVE or PAUSED subscription. |
| POST | `/subscriptions/{sub_id}/skip` | Owner | `{date,reason?}`; skips one scheduled date. |

Daily schedule generation is available to admins through `POST /deliveries/generate`, as a one-shot command (`python tasks.py schedule`), and as an optional Celery beat task. Without a configured worker/beat process, the administrator must select a date and use **Generate subscriptions** to create recurring deliveries. One-time order deliveries are created at checkout and do not use this command. Monthly billing is run by an admin endpoint, one-shot command, or optional month-start Celery task. Recurring jobs are inactive until `CELERY_ENABLED=true`, a private `REDIS_URL`, and one worker/beat process are configured. Monthly plans clamp start dates to month end (for example, a start on the 31st is due on the last day in shorter months). Schedule generation is retry-safe and closes older unconfirmed pending deliveries as `EXPIRED` with a missed-delivery reason and customer notification.

## Deliveries

| Method | Path | Access | Request / result |
|---|---|---|---|
| GET | `/deliveries/today` | DELIVERY | Assigned deliveries for current Asia/Kolkata business date. |
| GET | `/deliveries/history` | DELIVERY | Up to 500 assigned completed and exception deliveries, newest first; includes assigned executive and confirmation time. |
| GET | `/deliveries/mine` | CUSTOMER | Own delivery history. |
| GET | `/deliveries/{delivery_id}/qr.png` | CUSTOMER owner | PNG containing signed, expiring QR payload for a pending delivery. |
| POST | `/deliveries/verify` | DELIVERY, assigned executive only | `{delivery_id,hash}`; checks expiry/signature/replay, records UTC confirmation time and actor audit, notifies the customer, and deducts stock atomically. New QR signatures include customer, subscription, delivery, and scheduled date. |
| POST | `/deliveries/{delivery_id}/fail` | Assigned DELIVERY | `{reason}`; records a delivery exception. |
| POST | `/deliveries/{delivery_id}/retry` | ADMIN | `{date?,exec_id?}`; retries a failed/expired delivery with a fresh QR token, and an active executive assigned to the customer's area; defaults to tomorrow. |
| POST | `/deliveries/generate` | ADMIN | Optional `{date:"YYYY-MM-DD"}` (defaults to tomorrow); generates an idempotent recurring subscription schedule for today through 60 days ahead. |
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

Tax and discounts are represented on orders and bills but currently remain zero because the approved synopsis does not specify rates or discount rules. Payments are manual transaction records only; they do not collect money and no payment gateway is connected. In-app notifications are written in the same database transaction as their business event. Optional email notifications are disabled by default; configure SMTP and set `EMAIL_NOTIFICATIONS_ENABLED=true` to enable best-effort email after the transaction commits. Background scheduling requires the configured Celery broker and worker/beat processes; the daily task also closes past pending deliveries as expired/missed.

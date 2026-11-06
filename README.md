# Milk Dairy Management and Home Delivery System

IGNOU BCA BCSP-064 project starter for dairy products, subscriptions, area-based delivery, inventory, customer complaints, and monthly billing.

> **Specification status:** The referenced report and Appendix A were not available in the repository or message attachments when this implementation began. The code below follows only the module list in the prompt. Exact UT01–UT09/TC001–TC011 cases, report-specific design decisions, and scheduling/QR/billing rules must be verified against the report before claiming full compatibility.

## Stack

- Backend: Flask, SQLAlchemy, MySQL (SQLite fallback for local tests), JWT, bcrypt, Celery/Redis
- Frontend: React 18, Vite, Tailwind CSS, Chart.js
- Tests: pytest

## Structure

- `backend/`: Flask API, models, services, tasks, seed data, tests, and SQL bootstrap
- `frontend/`: React client
- `screenshots/`: add genuine screenshots after running the application

## Setup

1. Install Python 3.11+ and Node.js 20+. For MySQL/Redis-backed use, install and start those services.
2. Copy `backend/.env.example` to `backend/.env`; set unique secret values and a local MySQL URL.
3. Install backend requirements: `python -m venv .venv && . .venv/bin/activate && pip install -r backend/requirements.txt` (Windows: `.venv\\Scripts\\activate`).
4. From `backend/`, initialize migrations once with `flask db init`, then run `flask db migrate -m "initial schema"` and `flask db upgrade`.
5. Seed fake demo records with `python seed.py`.
6. Run the API from `backend/` with `flask --app app run`.
7. In another terminal, run Redis, then the worker from `backend/`: `celery -A tasks.celery worker --loglevel=info`.
8. Run the frontend: `cd frontend && npm install && npm run dev`.

Development fallback database is SQLite when `DATABASE_URL` is unset. Do not use the fallback secret values in production.

## Demo logins

The seed script uses fake accounts and demo-only passwords (change or remove them before any public deployment):

- Admin: `admin@example.test` / `DemoAdmin!234`
- Delivery executives: `executive1@example.test` / `DemoExec!1234`; `executive2@example.test` / `DemoExec!2234`
- Customers: `customer1@example.test` through `customer10@example.test` / `DemoCustomer!234`

## API

JSON API prefix is `/api`. Health check: `GET /api/health`. Authentication: `POST /api/auth/register`, `POST /api/auth/login`, and `GET /api/auth/me`. Catalogue: `GET /api/products`. Subscription, complaint, delivery, and inventory endpoints are documented by their route definitions in `backend/routes/` and are still under report-based verification.

## Tests

Run `cd backend && pytest -q`. The current tests cover health, customer registration/login, and public product listing. They are **not** the report's UT01–UT09/TC001–TC011 because those case descriptions were not supplied, and no test run is claimed here.

## Screenshots

`/screenshots` is reserved for actual application screenshots. None are included until the application is run and captured.

## Security notes

Never commit `.env`. Use long random `SECRET_KEY`, `JWT_SECRET_KEY`, and `DELIVERY_QR_SECRET` values. User passwords are bcrypt-hashed. Admin and executive accounts should be provisioned by trusted admin tooling rather than public registration.

## Compatibility and known limitations

The prompt identifies HMAC-SHA256 QR confirmation, nightly area assignment, monthly PDF bills, ratings, analytics, PDF/Excel reports, and supplier receipts. Their report-defined workflows are not yet implemented or verified. The current QR helper is only a signature primitive, and the nightly task deliberately does not invent an assignment policy. Refer to the report/Appendix A to complete and test those behaviors exactly.

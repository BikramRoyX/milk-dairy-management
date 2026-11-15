# Milk Dairy Management and Home Delivery System

Flask + SQLAlchemy + MySQL API and React 18 client for the IGNOU BCSP-064 report scope. The code is organized under `backend/` and `frontend/`; no production secrets or real customer data belong in this repository.

## Requirements

- Python 3.10+
- Node.js 20+
- MySQL 8+ and Redis 7+ for deployment; SQLite in-memory is used by pytest

## Local setup

1. Copy `.env.example` to `.env`, replace the placeholder secrets, and configure the MySQL URL.
2. Create the database: `mysql -u root -p < backend/schema.sql`.
3. Backend: `python -m venv .venv`, activate it, then `pip install -r backend/requirements.txt`; run `cd backend && python app.py`.
4. Frontend: `cd frontend && npm install && npm run dev` (Vite defaults to `http://localhost:5173`). Set `VITE_API_URL` if the API is not at `http://localhost:5000/api`.
5. Load only synthetic demo data with `cd backend && python seed.py`.
6. Run backend checks with `cd backend && pytest -v`; build the UI with `cd frontend && npm run build`.

Demo credentials and seeded data are documented in `backend/seed.py`. Change the demo passwords or remove the seed accounts before deploying. Start Celery worker and beat with the `tasks.celery` app for scheduled jobs. SMTP email delivery needs valid local environment settings; no real messages should be sent from test data.

## Scope and implementation notes

The intended workflows include role-separated customer, delivery-executive and admin screens; subscriptions; area/date-filtered daily deliveries; HMAC-SHA256 delivery confirmation; bills based on delivered drops; payment status; inventory, suppliers, complaints, dashboard and reports. The source report is the specification. Screen behavior and backend endpoints should be verified against its API table and data dictionary before deployment.

The attached report text has been supplied in the task, but no browser or local execution environment is available in this GitHub file-editing session. Do not treat the report's historical test table as a new test run. Tests, browser flows, database migration against MySQL, Redis jobs, SMTP and production deployment must be executed in an actual development environment before calling the application complete.

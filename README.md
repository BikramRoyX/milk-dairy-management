# Milk Dairy Management and Home Delivery System

Flask and React implementation of the IGNOU BCSP-064 report scope: customer subscriptions, area-assigned delivery schedule, signed QR confirmation, monthly bills, inventory, complaints, analytics, operational reports, supplier receipts.

## Stack and structure

Python/Flask, SQLAlchemy, MySQL, JWT, bcrypt, Celery/Redis, React 18, Tailwind CSS, Chart.js, pytest. Backend code is under `backend/` (`routes/`, `services/`, `tests/`, `schema.sql`). React/Vite frontend is under `frontend/`.

## Setup

Requirements: Python 3.10+, Node.js 20+, MySQL 8+, Redis 7+. Create the database schema with `mysql -u root -p < backend/schema.sql`. Copy `.env.example` to `.env`, change the credentials and generate unique random `JWT_SECRET_KEY` and `QR_SECRET` values; `.env` is ignored by git. Create and activate a Python virtual environment, then `pip install -r backend/requirements.txt`. Run `python backend/seed.py` for fake demo data only. Start the API with `cd backend && flask --app app run`. Start Celery worker and scheduler with `cd backend && celery -A tasks.celery worker -l info` and `celery -A tasks.celery beat -l info`. For the frontend: `cd frontend && npm install && npm run dev`; set `VITE_API_URL` if the API is not at `http://localhost:5000/api`.

For tests, from the repository root run `cd backend && pytest -v`. The test configuration uses SQLite in memory and does not require MySQL/Redis.

## Fake demo logins

After running the seed script: admin `admin@example.test` / `DemoAdmin!234`; executives `executive1@example.test` / `DemoExec!1234` and `executive2@example.test` / `DemoExec!2234`; customers `customer1@example.test` through `customer10@example.test` / `DemoCustomer!234`. Demo credentials are not production credentials.

## Environment variables

`DATABASE_URL` (MySQL SQLAlchemy URL), `JWT_SECRET_KEY`, `QR_SECRET`, `REDIS_URL`, `FRONTEND_ORIGIN`, and `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`. SMTP settings are placeholders: notification records are persisted, but email dispatch is not implemented in this version. Never commit secrets.

## Tests and verification

Tests target UT01-UT09 and TC001-TC011 from Chapter 7, with additional tests for related auth, billing, complaint, and report behavior. Tests and frontend build were not executed in this environment; see implementation handoff for verification limits.

## Scope differences to note

The API follows the report's REST paths and the SQL tables follow its data dictionary, including suppliers and stock receipts. The frontend is a minimal runnable role-based client rather than every screenshot-described screen. Email notification delivery, password reset, a complete admin product/payment interface, and image-based frontend QR scanning are not implemented. Monthly billing PDF generation is present, but PDF bytes are not persisted; the download endpoint regenerates a summary PDF. Chapter 7 test cases are represented in pytest, but should be run locally and the actual pytest output recorded before claiming test results.

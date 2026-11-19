# Milk Dairy Management and Home Delivery System

**Application brand:** Milkroute

**Academic project:** IGNOU BCA BCSP-064

Milkroute is a React and Flask application for customer accounts, dairy products, subscriptions, delivery assignment and QR confirmation, billing, manual payment records, inventory, complaints and reports.

## Review the application

The owner supplied this Vercel address for college review: [https://milk-dairy-management-xi.vercel.app/](https://milk-dairy-management-xi.vercel.app/). The address has not been verified from this checkout. A working frontend also needs a deployed Flask API and a migrated MySQL-compatible database.

### Reviewer accounts

When the isolated review database is seeded, these shared fictional accounts are available:

| Role | Email | Password |
|---|---|---|
| Admin | admin@example.test | DemoAdmin!234 |
| Delivery executive | executive1@example.test | DemoExec!1234 |
| Delivery executive | executive2@example.test | DemoExec!2234 |
| Customer | customer1@example.test through customer10@example.test | DemoCustomer!234 |

The reviewer panel on the login page is shown only when Vercel has VITE_REVIEW_DEMO=true. The buttons fill the login form; the reviewer still submits it. These logins work only if the isolated review API database has been migrated and seeded. The users share editable fictional records, so reviewer changes are visible to others. Never enter personal or payment information.

**Do not use these shared accounts or seed data in production.** The demo seeder refuses production, requires an explicit opt-in and a matching dedicated demo database URL, refuses non-empty databases, and never creates or drops schema.

## Hosting architecture

- **Source and CI:** GitHub
- **Frontend:** React 18, Vite, Tailwind CSS, React Router, Axios, React Hook Form, Chart.js and Lucide React; hosted on Vercel
- **API:** Python 3.11, Flask, SQLAlchemy, JWT and bcrypt; hosted on Render
- **Database:** MySQL 8 (local/CI) or MySQL-protocol-compatible TiDB Cloud Starter (review hosting)
- **Recurring jobs:** Celery with Redis broker; disabled unless a Redis URL and worker are configured
- **AI coding assistance:** Codex

SQLite is used for fast isolated unit tests. CI validates migrations and integration behavior on disposable MySQL 8. TiDB Cloud Starter is MySQL-compatible but is not Oracle MySQL 8; confirm that your evaluator accepts it if the synopsis requires the exact engine. Production and staging connections require MySQL TLS. Celery/Redis scheduling and SMTP email are opt-in because each needs separately configured services/credentials.

## Configure the live review environment

1. Create an isolated TiDB Cloud Starter MySQL-compatible resource for review. Do not use a production database for demo accounts.
2. Copy the TiDB connection details. Store a SQLAlchemy URL in Render as DATABASE_URL and DEMO_DATABASE_URL: `mysql+pymysql://USER:URL_ENCODED_PASSWORD@HOST:4000/DATABASE_NAME`. Keep the URL private. Follow TiDB's TLS instructions and provide its CA certificate to Render as a secret file; set DB_SSL_CA to that file path.
3. Create a Render web service from render.demo.yaml for the review environment. Set APP_ENV=staging, FRONTEND_ORIGIN=https://milk-dairy-management-xi.vercel.app, and two independent random secrets of at least 32 characters for JWT_SECRET_KEY and QR_SECRET.
4. In the Render Shell for that review service, apply the initial migration with flask --app app db upgrade. The baseline rejects a database that already has application tables. Use a new empty review database.
5. In the same isolated Render Shell, temporarily set ALLOW_DEMO_SEED=true and run python seed.py from the backend service root. Then set ALLOW_DEMO_SEED=false again. The seeder only adds synthetic data.
6. In Vercel, set VITE_API_URL to the actual Render API URL ending in /api, for example https://YOUR-RENDER-SERVICE.onrender.com/api. Set VITE_REVIEW_DEMO=true for the review site, then redeploy Vercel. These are public frontend settings; never place secrets in VITE_* variables.
7. Confirm https://YOUR-RENDER-SERVICE.onrender.com/api/health/ready returns HTTP 200, then open the supplied Vercel URL and test each role.

The Render and Vercel account settings, TiDB resource, URLs, and live health results are not stored in this repository. Do not treat the example URLs as real deployments.

## Local setup

Requirements: Python 3.11, Node.js 24, npm, and access to a disposable local MySQL 8 database for integration tests. SQLite remains sufficient for fast unit tests.

1. Create a virtual environment and install backend dependencies:
   ~~~powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   Copy-Item .env.development.example .env
   ~~~
2. Put local development settings and unique random JWT/QR secrets in backend/.env. Never commit that file. Use a disposable database.
3. Apply schema migrations and start the API:
   ~~~powershell
   flask --app app db upgrade
   flask --app app run
   ~~~
4. In a second terminal, configure the frontend and start Vite:
   ~~~powershell
   cd frontend
   npm ci
   npm run dev
   ~~~
   By default local Vite calls http://localhost:5000/api. Set VITE_API_URL if your API uses another address.

## Test and validation

- Fast unit suite: from backend/, run python -m pytest -v; it uses SQLite in memory by default.
- MySQL integration suite: use a local disposable MySQL 8 database named with a `_test` suffix and set `APP_ENV=testing` and `TEST_DATABASE_URL=mysql+pymysql://<user>:<password>@127.0.0.1:3306/milkroute_test`. Then run `flask --app app db upgrade`, `python scripts/validate_mysql_schema.py`, `flask --app app db check`, and `python -m pytest -v`.
- Frontend: from frontend/, run npm ci and npm run build.
- GitHub Actions runs SQLite tests, disposable MySQL 8 migration/schema/integration tests, secret-policy validation, dependency installation and the Vite production build.

Tests must use only synthetic disposable data. Test database URL validation rejects remote MySQL hosts and local MySQL databases without the `_test` suffix. SQLite tests do not verify MySQL constraints or lock behavior.

## API and operations

The endpoint inventory and role permissions are documented in [backend/API.md](backend/API.md). Deployment and backup planning is in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). Asia/Kolkata is the business timezone. Manual payment endpoints record transactions; there is no payment gateway. Tax and discount remain zero until an approved rate is defined.

Admin can create a delivery schedule in the delivery-management screen and generate monthly bills in Billing. One-shot alternatives are `python tasks.py schedule` and `python tasks.py billing --month MM --year YYYY` from the backend service directory. Automatic daily scheduling and month-start billing use the optional Celery worker/beat process; it requires Redis and must be deployed separately. Do not claim automatic jobs are active until REDIS_URL and the worker are configured and observed running.

## Environment variables

Use the .env.example templates as examples only. Render stores private API variables: APP_ENV, DATABASE_URL, JWT_SECRET_KEY, QR_SECRET, FRONTEND_ORIGIN, MySQL TLS/pool settings, optional Redis/Celery settings, and optional SMTP settings. Vercel needs only the public VITE_API_URL and optional VITE_REVIEW_DEMO. Never store database passwords, JWT/QR secrets, Redis credentials, SMTP passwords, or personal data in GitHub or frontend variables.

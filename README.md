# Milk Dairy Management and Home Delivery System

**Application brand:** Milkroute

**Academic project:** IGNOU BCA BCSP-064

Milkroute is a React and Flask application for customer accounts, dairy products, subscriptions, delivery assignment and QR confirmation, billing, manual payment records, inventory, complaints and reports.

## Production deployment

The owner supplied [https://milk-dairy-management-xi.vercel.app/](https://milk-dairy-management-xi.vercel.app/) as the Vercel site. A working production site requires a deployed Flask API, a migrated production database, and the correct private provider settings.

### User accounts

There are no shared demo accounts or prefilled demo credentials on the login page. Customers can create their own accounts through registration. Administrators can self-register when the deployment owner has configured and privately shared the administrator registration key. Delivery accounts are created by an administrator.

To enable administrator self-registration, configure `ADMIN_REGISTRATION_KEY` as a unique random secret of at least 32 characters in Render's private backend environment settings, then redeploy. Give the key only to approved administrators through a secure channel; never put it in Vercel variables, frontend code, chat, or Git. On the login page, choose **Dairy administrator → Create administrator account**, enter the business name, service area, key, and account details, then sign in using the created account. Admin login opens **Admin → Overview** and shows the registered business name and service area. If the key is not configured, administrator registration remains disabled. As an alternative bootstrap path, run `flask --app app:app create-admin` from `backend/` after migrations; it refuses to run once an administrator already exists and reads the password without echoing it. After an administrator signs in, create delivery-executive accounts from **Admin → Employees**. Public registration cannot create delivery accounts.

### Role-specific sign-in and workspaces

The sign-in page offers three portals: **Customer**, **Dairy administrator** (the synopsis's Administrator role), and **Delivery executive**. Use `/login?portal=customer`, `/login?portal=admin`, or `/login?portal=delivery` to open a portal directly. The API checks that the selected portal matches the account's stored role before issuing a JWT, and successful sign-in opens that role's home page: `/customer/home`, `/admin/overview`, or `/delivery/today`. Protected routes send a signed-in user attempting another role's URL back to their own workspace. Customer self-registration creates a CUSTOMER account; administrator self-registration requires the private key described above; an administrator creates delivery-executive accounts. Each role receives its own route set, navigation, and workspace styling, consistent with the synopsis's “Login page (All)” design.

## Hosting architecture

- **Source and CI:** GitHub
- **Frontend:** React 18, Vite, Tailwind CSS, React Router, Axios, React Hook Form, Chart.js and Lucide React; hosted on Vercel
- **API:** Python 3.11, Flask, SQLAlchemy, JWT and bcrypt; hosted on Render
- **Database:** MySQL 8 or a MySQL-protocol-compatible TiDB deployment
- **Recurring jobs:** Celery with Redis broker; disabled unless a Redis URL and worker are configured
- **AI coding assistance:** Codex

SQLite is used for fast isolated unit tests. CI validates migrations and integration behavior on disposable MySQL 8. TiDB Cloud Starter is MySQL-compatible but is not Oracle MySQL 8; confirm that your evaluator accepts it if the synopsis requires the exact engine. Production and staging connections require MySQL TLS. Celery/Redis scheduling and SMTP email are opt-in because each needs separately configured services/credentials.

Password recovery sends a one-time, expiring email link only when SMTP is configured on the backend. Set `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, and any provider-required `SMTP_USER`/`SMTP_PASS` in Render's secret environment settings. The customer opens the emailed link, chooses a new password, and then signs in with that password. Without a working SMTP configuration, the app intentionally does not reveal or return reset tokens in its API response.

## Configure the production environment

1. Configure the Render service from `render.yaml` with a production `DATABASE_URL`, independent random `JWT_SECRET_KEY` and `QR_SECRET`, exact `FRONTEND_ORIGIN`, and MySQL TLS settings. Set `ADMIN_REGISTRATION_KEY` in Render's private environment to enable administrator self-registration; leave it unset to disable that path. In TiDB IP Access Control, allow the Render service's outbound IP ranges from its Dashboard **Connect → Outbound** tab; allowing only your computer's IP does not allow Render. See [Render outbound IP addresses](https://render.com/docs/outbound-ip-addresses). Keep all credentials in Render, not in GitHub or Vercel.
2. Use a dedicated production database. In Render Shell (service root `backend`), run `flask --app app db upgrade` only after confirming the database is empty and intended for this application. The initial migration refuses databases that already contain application tables; do not run it against existing customer data.
3. In Vercel, set `VITE_API_URL` to the production Render API URL ending in `/api`, then redeploy. No demo-account or demo-mode setting is required.
4. Verify `/api/health/ready` reports database and schema checks as `ok`, and test registration in a separate staging environment before inviting real users.

The Render and Vercel account settings, TiDB resource, URLs, and live health results are not stored in this repository.

## Local setup

Requirements: Python 3.11, Node.js 24, npm, and access to a disposable local MySQL 8 database for integration tests. SQLite remains sufficient for fast unit tests.

1. Create a virtual environment and install backend dependencies:
   ~~~powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   Copy-Item .env.example .env
   ~~~
2. Put local development settings and unique random JWT/QR secrets in backend/.env. Set a separate `ADMIN_REGISTRATION_KEY` there if you want to test administrator signup locally. Never commit that file. Use a disposable database.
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

Use `backend/.env.example` for local backend settings. The backend test, staging, and production example files are separate environment-specific references; `frontend/.env.example` contains only the public API URL. Render stores private API variables: APP_ENV, DATABASE_URL, JWT_SECRET_KEY, QR_SECRET, optional ADMIN_REGISTRATION_KEY, FRONTEND_ORIGIN, MySQL TLS/pool settings, optional Redis/Celery settings, and optional SMTP settings. Vercel needs only the public VITE_API_URL. Never copy downloaded hosted secrets into source files, or store database passwords, JWT/QR/admin-registration secrets, Redis credentials, SMTP passwords, or personal data in GitHub or frontend variables.

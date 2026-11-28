# Plan: Unify & Polish UI + Delivery Account Rules

## Goal
Make the app more attractive, consistent and responsive (refine the existing Milkroute brand),
ensure **delivery accounts are created only by an admin**, and ensure **delivery staff can only
sign in through the Delivery portal**.

## Current state (verified)
- Backend already enforces the rules:
  - `backend/routes/auth.py:378` `POST /auth/staff` is `@role_required('ADMIN')` → creates `DELIVERY` users.
  - `backend/routes/auth.py:201` signup rejects `DELIVERY`.
  - `backend/routes/auth.py:292` login rejects portal/role mismatch.
  - Frontend `auth.jsx:18,29` re-checks role on login/signup.
- Admin creates executives in `frontend/src/pages/admin.jsx:99` (`EmployeesPage`).
- Gaps to fix:
  1. `frontend/src/pages/LandingPage.jsx:52` advertises "Delivery signup" (`/signup?portal=DELIVERY`) — rejected by backend.
  2. `frontend/src/pages/SignupPage.jsx:27` still lists `DELIVERY` as a signup role.
  3. `frontend/src/pages/LoginPage.jsx:198-203` always shows "Create account", even on the Delivery portal.
  4. Login/Signup use ad-hoc Tailwind, ignoring the polished `.auth-*` design system in `style.css:238-332` (dead CSS + inconsistency).
  5. Delivery workspace classes (`delivery-route-stats`, `quick-action-grid/card`, `delivery-welcome-banner`, `delivery-stop-list/card`, `delivery-next-stops`) are **missing from `style.css`** → delivery dashboard is unstyled.
  6. `EmployeesPage` uses `window.prompt/confirm` (`admin.jsx:134-145`) — inconsistent with the Modal design system.

## Tasks (ordered)

### 1. Shared auth layout component
- Add `frontend/src/components/AuthLayout.jsx`: brand panel (gradient, role list, back-to-home) +
  form panel slot, using existing `.auth-page`, `.auth-brand-panel`, `.auth-form-wrap`,
  `.auth-form-panel`, `.mobile-brand` classes. Responsive via existing `@media` rules in `style.css`.

### 2. Rebuild LoginPage on the design system
- Rewrite `frontend/src/pages/LoginPage.jsx` to use `AuthLayout` + `.portal-picker`/`.portal-option`
  role selector (already styled at `style.css:264-281`), `.auth-password-input`, `.auth-submit`.
- Keep `login(email,password,portal)` + `homeFor` behavior unchanged.
- Delivery portal: replace the "Create account" footer with an info note
  "Delivery accounts are created by your dairy administrator." (no signup link).

### 3. Rebuild SignupPage + enforce delivery rule
- Rewrite `frontend/src/pages/SignupPage.jsx` on `AuthLayout`.
- Remove `DELIVERY` from `ROLES` (`SignupPage.jsx:27-32`).
- If `?portal=DELIVERY`, render a friendly "Delivery accounts are created by an administrator"
  state with a link to `/login?portal=DELIVERY` instead of the form.
- Keep admin key + customer fields; preserve `signup(payload)` contract.

### 4. Fix landing-page delivery CTA
- `frontend/src/pages/LandingPage.jsx:52`: replace "Delivery signup" secondary action with a
  non-link note (e.g. "Accounts created by your dairy admin") or remove the secondary button.
- Update `steps` copy (`LandingPage.jsx:57`) to state delivery accounts are admin-created.

### 5. Add missing delivery-workspace CSS (responsive)
- Append to `frontend/src/style.css` a `/* Delivery workspace */` section defining:
  `.delivery-route-stats` (grid, 4→2→1 cols), `.delivery-quick-actions`,
  `.quick-action-grid`/`.quick-action-card`, `.delivery-welcome-banner` (+ copy/actions),
  `.delivery-next-stops`, `.delivery-stop-list`/`.delivery-stop-card`/`.delivery-stop-info`,
  with `@media (max-width:760px)` and `(max-width:480px)` breakpoints matching existing patterns.
- Reuse brand tokens (`--green-*` role accents, `#1d4ed8` accents) for consistency.

### 6. Polish Employees (delivery creation) page
- Replace `window.prompt`/`window.confirm` in `admin.jsx:134-145` with a small `Modal` for
  "Change area" and a confirm `Modal` for activate/deactivate, matching `ui.jsx` Modal usage.
- Keep `/auth/staff` calls unchanged.

### 7. Global consistency touch-ups
- Ensure new auth pages are responsive (brand panel hidden <760px via existing rules).
- Verify focus-visible/hover states inherited from `.button`/`.field`/`.portal-option`.
- No changes to backend, routes, or API contracts.

## Validation
- `cd frontend; npm run build` must succeed.
- Manual: `/login?portal=DELIVERY` shows admin-created note (no signup); `/signup?portal=DELIVERY`
  shows the info state; admin can create an executive; new executive can log in only via Delivery portal.
- Confirm delivery dashboard at `/delivery/today` is styled and responsive.

## Out of scope
- Backend changes, the 1,189-line `WorkspacePage.jsx` refactor, and unrelated review findings.
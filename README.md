# Lead Recovery Copilot

A simple lead follow-up tool for small service businesses. It helps an owner keep incoming enquiries in one place, see which leads need attention, and avoid forgetting the next follow-up.

I built this project to work on a practical business problem: businesses can lose potential customers when enquiries are missed or nobody follows up on time.

## What it does

- Capture a new enquiry through a public enquiry form with a hidden honeypot spam field and request throttling.
- Keep lead details and status in one dashboard.
- Search leads and filter them by status.
- Track overdue and upcoming follow-ups.
- Update a lead's status and follow-up date.
- Show basic lead counts and follow-up reminders.
- Edit the business profile and service list.
- Protect owner-only dashboard actions with a signed session cookie.
- Throttle repeated login attempts and public enquiry submissions.
- Generate a draft customer acknowledgement and follow-up recommendation through an owner-only Gemini API endpoint.

The current version supports in-app reminders and message text/prefill workflows. It does **not** send email or SMS automatically.

## How it works

- **Frontend:** React, TypeScript and Vite.
- **Backend:** Python, FastAPI and Pydantic.
- **Database:** MongoDB through Motor.
- **Authentication:** bcrypt password hashes and JWT-backed, HTTP-only session cookies with server-side revocation on logout.
- **API:** FastAPI routes are grouped under the `/api` prefix.

The public enquiry submission and business-profile read are intentionally available without signing in. Lead listing, lead updates, reminders, statistics, demo-data management, business-profile updates and the AI reply endpoint require an owner session. The AI endpoint needs a server-side `GEMINI_API_KEY`; generated replies are returned for review and are not sent automatically.

## Run locally

You need Python, Node.js, MongoDB and the dependencies listed in the project manifests.

1. Clone the repository and create your backend environment.
2. Copy `backend/.env.example` to `backend/.env`.
3. Set `MONGO_URL`, `DB_NAME`, and a unique `JWT_SECRET` of at least 32 characters.
4. Set `OWNER_EMAIL` and `OWNER_PASSWORD` before running the seed script. Use a unique password of at least 12 characters (maximum 72 UTF-8 bytes).
5. Install backend dependencies from `backend/requirements.txt`.
6. Run the seed script from the backend directory: `python seed.py`.
7. Start the API with `uvicorn server:app --host 0.0.0.0 --port 8001 --reload`.
8. In `frontend/`, run `npm install --legacy-peer-deps` followed by `npm run dev`.

The frontend development server should proxy `/api` requests to the backend. The exact commands for frontend package installation depend on the package manager lockfile in the repository.

## Environment variables

See [backend/.env.example](backend/.env.example).

- `MONGO_URL` — MongoDB connection string.
- `DB_NAME` — database name.
- `JWT_SECRET` — unique signing secret; at least 32 characters.
- `COOKIE_SECURE` — defaults to `true`. Set to `false` only for local HTTP development.
- `CORS_ORIGINS` — optional comma-separated list of exact frontend origins. Leave empty for same-origin deployments. Wildcard origins are rejected because this app uses credentialed session cookies.
- `OWNER_EMAIL` and `OWNER_PASSWORD` — required by the seed script; no default owner password is shipped.
- `GEMINI_API_KEY` — optional; enables the AI reply endpoint. Keep it on the server and never expose it in frontend code.
- `GEMINI_MODEL` — optional model override; the backend has fallback candidates.

Never commit your real `.env` file or share production secrets.

## Tests

Backend tests live in `backend/tests/`. From the backend directory, run:

```bash
pytest tests/test_auth_security.py tests/test_cors_config.py tests/test_rate_limit.py tests/test_auth_routes.py
```

The security suite covers signing-key validation, token expiry and tampering, cookie flags, password verification, explicit-origin CORS configuration, request throttling, honeypot handling, login/logout route behavior, and database-aware health checks. GitHub Actions verifies the backend tests and frontend TypeScript/build steps on every push and pull request.

## Current scope and limitations

- Email and SMS delivery are not implemented; reminders are shown in the app.
- The current data model is intentionally single-owner. The seed script refuses to add a second owner because leads and business settings are not tenant-scoped yet.
- Demo leads are sample data and should not be presented as real customer activity.
- This is a working portfolio project, not a claim of production readiness. Login attempts are limited to 5 per IP per 15 minutes and public enquiry submissions to 5 per IP per 10 minutes. The rate limiter is per-process and resets on restart; use shared Redis/Valkey throttling before scaling to multiple backend instances. Before using it with real customer data, add deployment-specific monitoring, backup/recovery procedures, tenant isolation if supporting multiple businesses, and a full security review.

## Why I built it

I wanted to build something tied to a real operational problem rather than another generic landing page. The main workflow is straightforward: capture an enquiry, keep its status visible, and make the next follow-up harder to forget.

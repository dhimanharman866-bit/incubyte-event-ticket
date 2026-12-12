# Encore

Encore is a full-stack event ticket booking app. Customers can find events, book multiple tickets and cancel before the event starts. Admins can publish and edit events, increase inventory and delete events without booking history.

![Event dashboard](docs/discover.png)

## Local setup

Tested on Windows with Python 3.10, PostgreSQL 17, Node 24 and npm 11. The PowerShell examples start at the repository root. Install the PostgreSQL command-line tools and put their bin directory on PATH. Start PostgreSQL and use a local role that can create databases, or ask the database owner to create both databases for your role. The examples use the local postgres role. Change it to match your setup.

### Database and API

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
$env:PGPASSWORD = Read-Host -MaskInput "Local PostgreSQL password"
createdb -h 127.0.0.1 -U postgres encore
createdb -h 127.0.0.1 -U postgres incubyte_test
$env:DATABASE_URL = "postgresql+psycopg2://postgres@127.0.0.1:5432/encore"
$env:TEST_DATABASE_URL = "postgresql+psycopg2://postgres@127.0.0.1:5432/incubyte_test"
$env:JWT_SECRET = python -c "import secrets; print(secrets.token_hex(32))"
python -m alembic upgrade head
python -m backend.demo admin@example.com --sample
python -m uvicorn backend.main:app --reload
```

Use PowerShell 7 for masked prompts. Create the databases and demo user once. The demo command prompts for a new password and inserts six sample events. Omit `--sample` to create only an admin. Use a new email for each admin. Public registration accepts email and password only. Passwords require at least eight characters and at most 72 UTF-8 bytes. Sign in with the demo email and your chosen password to see admin controls.

Keep environment variables local. Restore them in new terminals. Changing the random signing key invalidates existing tokens. The API runs on [port 8000](http://127.0.0.1:8000/docs). Alembic revisions 001–003 create users, events and bookings in order.

### Frontend

In another terminal run the following commands.

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open [Encore](http://localhost:5173). Vite proxies /api to port 8000. Use `npm.cmd run build` for the production bundle and `npm.cmd run preview -- --host 127.0.0.1` to serve it locally on port 4173.

## Verification

Stop the API temporarily with Ctrl+C to reuse the configured Python terminal. Migrate the dedicated test database before testing.

```powershell
$appDatabase = $env:DATABASE_URL
try {
  $env:DATABASE_URL = $env:TEST_DATABASE_URL
  python -m alembic upgrade head
  python -m pytest -q --junitxml=docs/results.xml
} finally {
  $env:DATABASE_URL = $appDatabase
}
```

[JUnit report](docs/results.xml) · [Verification notes](docs/verification.md)

The fixtures check the database name, use unique identities and event codes, and exercise FastAPI through TestClient. Test rows remain in incubyte_test. The concurrency test starts two buyers at a barrier and checks both responses and committed inventory. The registration tests from the initial commit remain in the suite. Use `git log --reverse --oneline` to follow the red, green and refactor commits.

For the optional browser check, run the API and production preview as above with the seeded demo database. In a third terminal activate the virtual environment and run the following with Microsoft Edge installed.

```powershell
python -m pip install playwright
$env:DEMO_EMAIL = "admin@example.com"
$env:DEMO_PASSWORD = Read-Host -MaskInput "Demo admin password"
python scripts/browser_smoke.py
Remove-Item Env:DEMO_PASSWORD
```

The script creates a temporary customer account, books and cancels tickets, signs back in and exercises all four admin actions. It writes screenshots to docs. Use a fresh sample calendar with available concert tickets and a sold-out event. Customer and cancellation records persist.

## API and business rules

Send JSON request bodies and use `Authorization: Bearer <access_token>` on protected requests. JWTs expire after four hours. The API loads the stored role for each request. The React app keeps the token in session storage.

| Method and path | Access and behavior |
| --- | --- |
| POST /api/auth/register | Public. Creates a regular user. Duplicate email returns 409 and extra fields return 422. |
| POST /api/auth/login | Public. Returns the bearer token and admin flag. |
| GET /api/events | Signed in. Lists upcoming events in chronological order. |
| GET /api/events/search | Signed in. Combines name, venue, category, date_from, date_to, min_price and max_price. |
| POST /api/events | Admin. Creates an event with unique code, name, venue, category, starts_at, price and seats. |
| PUT /api/events/{id} | Admin. Replaces event details while preserving inventory. |
| DELETE /api/events/{id} | Admin. Returns 409 if booking records reference the event. |
| POST /api/events/{id}/add-seats | Admin. Adds a positive integer seats value. |
| POST /api/events/{id}/book | Signed in. Accepts a positive integer tickets value. |
| GET /api/bookings/me | Signed in. Includes confirmed and cancelled bookings with event information. |
| POST /api/bookings/{id}/cancel | Owner only, once, before the start. |

Search uses case-insensitive partial text matching and inclusive UTC calendar and price bounds. The UI displays local event times and Indian rupees. The API expects a timezone-aware start time. Event codes are case-sensitive. Dates and prices on the dashboard reflect current event details.

SQLAlchemy runs parameterized PostgreSQL statements in transactions. Booking locks the event row, verifies time and inventory, deducts tickets and inserts the confirmed record with its total at purchase time. Cancellation locks the booking, checks ownership and status, then locks the event and restores inventory in the same transaction. A failure rolls back all writes. This preserves totals across subsequent price changes and prevents two buyers taking the last seat.

## Screenshots

![Administrator dashboard](docs/admin.png)

<img src="docs/tickets.png" width="320" alt="Mobile booking history and cancellation">

## My AI Usage

I used OpenAI Codex to interpret the assessment, write API tests, implement the backend and frontend, run PostgreSQL and browser checks, troubleshoot failures and draft these instructions. I specified the stack, required a strict 422 for public admin registration and directed the test-first workflow. Codex continued the local commits after the initial registration tests.

AI accelerated the repetitive setup and helped exercise the same workflows at the HTTP, database and browser levels. The checks mattered. The first admin browser run matched two inputs, so the locator had to be scoped to the dialog. A separate regression test showed that default validation errors echoed short passwords. The final handler includes only field locations and messages. These findings illustrate why I relied on observed failures and stored state to evaluate generated code.

### Prompts and verification

The [prompt index](prompts/README.md) links each request to its location in the available Codex transcript. It also identifies the tests and implementation files that document the outcome. The [pytest report](docs/results.xml) records individual test results, and the [verification notes](docs/verification.md) cover the browser checks.

The conversation archive is incomplete. The assessment requires a native export or public share link for every session, including later UI work.

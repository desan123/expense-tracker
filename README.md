# Expense Tracker

An expense tracker with a Python REST API and an Android app published on the Google Play Store. Users record daily expenses and see monthly totals.

## Goals

- Add, edit, delete, and list daily expenses.
- View a monthly summary: total spent, totals per category, and spending per day.
- Set an optional monthly budget and see how much is left.
- Publish the Android app to Google Play.

## Architecture

```
Android app  --HTTPS/JSON-->  Python API (FastAPI)  -->  Database (SQLite for dev, PostgreSQL for prod)
```

| Part | Choice | Reason |
|------|--------|--------|
| API | Python 3.11+, FastAPI | Automatic docs at `/docs`, request validation, easy to test |
| ORM | SQLAlchemy 2.x + Alembic | Standard, supports SQLite and PostgreSQL, handles migrations |
| Auth | JWT (email + password) | Each user sees only their own expenses |
| Tests | pytest | API and summary logic tests |
| Mobile app | To be decided (see below) | Google Play requires an Android build (AAB) |
| API hosting | Render, Railway, or AWS | The app needs a public HTTPS URL |

### Mobile app options

Google Play needs a signed Android App Bundle. Python alone is possible but limited for mobile:

1. **Flutter** (recommended): best Play Store support and UI quality. Talks to the Python API.
2. **Kivy / BeeWare**: write the app in Python. Smaller community, harder packaging.
3. **React Native**: good option if you know JavaScript.

The API is the same for all three, so we build it first.

## Data model

**User**: `id`, `email`, `password_hash`, `created_at`

**Category**: `id`, `user_id`, `name`

**Expense**: `id`, `user_id`, `category_id`, `amount`, `description`, `expense_date`, `created_at`

**Budget**: `id`, `user_id`, `month` (YYYY-MM), `amount`

Amounts are stored as integers in the smallest currency unit (for example cents or paise) to avoid rounding errors.

## Planned API endpoints

Base path: `/api/v1`

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/auth/register` | Create an account |
| POST | `/auth/login` | Get a JWT |
| GET | `/categories` | List categories |
| POST | `/categories` | Create a category |
| POST | `/expenses` | Add an expense |
| GET | `/expenses?date=YYYY-MM-DD` | List expenses for one day |
| GET | `/expenses?month=YYYY-MM` | List expenses for one month |
| PUT | `/expenses/{id}` | Update an expense |
| DELETE | `/expenses/{id}` | Delete an expense |
| GET | `/summary/daily?date=YYYY-MM-DD` | Total for a day |
| GET | `/summary/monthly?month=YYYY-MM` | Monthly total, per-category totals, per-day totals, budget remaining |
| PUT | `/budgets/{month}` | Set the budget for a month |

## Planned project structure

```
expense-tracker/
├── README.md
├── requirements.txt
├── .env.example
├── app/
│   ├── main.py          # FastAPI entry point
│   ├── config.py        # Settings from environment variables
│   ├── database.py      # DB engine and session
│   ├── models.py        # SQLAlchemy models
│   ├── schemas.py       # Pydantic request/response models
│   ├── security.py      # Password hashing, JWT
│   └── routers/
│       ├── auth.py
│       ├── categories.py
│       ├── expenses.py
│       ├── summary.py
│       └── budgets.py
├── alembic/             # Database migrations
├── tests/
└── mobile/              # Android app (added later)
```

## Roadmap

1. **API foundation**: project setup, database, user registration and login.
2. **Expenses**: CRUD for expenses and categories.
3. **Summaries**: daily and monthly reports, budgets.
4. **Tests and hardening**: pytest, input validation, rate limiting, CORS.
5. **Deploy the API**: Docker, hosted PostgreSQL, HTTPS.
6. **Mobile app**: screens for add expense, daily list, monthly summary.
7. **Google Play release**: see checklist below.

## Running locally

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:SECRET_KEY = "any-long-random-string"   # optional locally; required in production
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs to try the API. Register at `/api/v1/auth/register`, then click **Authorize** and paste the returned `access_token`.

Run the tests with `pytest`.

Settings are read from environment variables (see `.env.example`): `SECRET_KEY`, `DATABASE_URL`, `ACCESS_TOKEN_MINUTES`. The tables are created automatically at startup. Alembic migrations are not set up yet.

## Google Play release checklist

- Google Play Developer account (one-time US$25 fee).
- Signed Android App Bundle (`.aab`) with an upload key.
- App name, description, icon (512x512), feature graphic, and screenshots.
- Privacy policy URL (required because the app stores user accounts and financial data).
- Data safety form and content rating questionnaire.
- API reachable over HTTPS only.
- New personal developer accounts must run a closed test with testers before production release. Check the current Play Console requirements when you reach this step.

## Security notes

- Passwords are hashed (bcrypt or argon2), never stored in plain text.
- Secrets (JWT key, database URL) live in environment variables, not in code.
- Every query filters by the authenticated user's id.
- All input is validated with Pydantic.

## Open questions

1. Mobile framework: Flutter, Kivy, or React Native?
2. Single currency or multiple currencies?
3. Do you need user accounts and cloud sync, or a single-device app?
4. Where do you plan to host the API?

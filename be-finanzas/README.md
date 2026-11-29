# Quesito Finance API

A small FastAPI backend for the Quesito personal finance dashboard. It uses PostgreSQL, SQLAlchemy 2, Alembic migrations, and Pydantic v2.

Authentication uses a signed HttpOnly cookie session. Finance data is scoped per user.

## Stack

- FastAPI + Uvicorn
- SQLAlchemy 2.0 (sync sessions)
- PostgreSQL 17 (Docker)
- Alembic migrations
- Pydantic v2 + pydantic-settings
- Argon2 password hashing + JWT session cookies
- pytest + ruff

## Quick start

```bash
cd be-finanzas

cp .env.example .env
docker-compose up -d db

python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

alembic upgrade head
python -m app.seed

uvicorn app.main:app --reload
```

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- Health check: http://localhost:8000/api/v1/health

Or use the included `Makefile`:

```bash
make db install migrate seed run
```

## Environment

| Variable | Default | Description |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+psycopg://finance:finance@localhost:5432/finance` | SQLAlchemy database URL |
| `CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated frontend origins |
| `ENVIRONMENT` | `development` | Environment label |
| `SECRET_KEY` | dev-only default | Signs session tokens. **Change it before deploying.** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `10080` | Session lifetime (7 days) |
| `AUTH_COOKIE_NAME` | `quesito_session` | HttpOnly session cookie name |
| `COOKIE_SECURE` | `false` | Set `true` behind HTTPS |

The Docker database uses user/password/database `finance`. If port `5432` is already taken, set `POSTGRES_PORT=5433` for Docker and update `DATABASE_URL` to use port `5433`.

> This repo was tested with the standalone `docker-compose` binary. If you use the Docker Compose plugin instead, `docker compose up -d db` works the same way (and `make db COMPOSE="docker compose"` also works).

## Data model

| Table | Purpose |
| --- | --- |
| `users` | Login identity and personal profile: email, password hash, full name, avatar color |
| `accounts` | Checking, savings, credit, cash, or investment accounts. Each account has its own `currency`: `USD` or `CLP`. |
| `categories` | Transaction categories with a display icon/color and income/expense kind. Names are unique per user. |
| `transactions` | Signed by `type` (`income` or `expense`); `amount` is always positive. Currency is inherited from the assigned account. |
| `budgets` | One monthly limit per category, month, and currency; `month` is normalized to the first day |

Every finance row belongs to a user. All list, detail, dashboard, update, and delete operations are scoped to the authenticated user.

Creating, updating, or deleting a transaction with an `account_id` adjusts that account's balance by the signed transaction amount. The dashboard's `total_balance` is the sum of active account balances for the requested currency, so it stays in sync automatically.

Multi-currency values are **not converted**. Dashboard, transaction, cash-flow, and budget queries are scoped with `currency=USD` or `currency=CLP`, and the frontend switches between them. A transaction without an account keeps the currency sent by the client. Changing an account's currency relabels its transactions; it does not convert their amounts.

## Endpoints

All routes are under `/api/v1`.

| Method | Route | Notes |
| --- | --- | --- |
| `POST` | `/auth/register` | Create an account, default categories, and start a session |
| `POST` | `/auth/login` | Sign in and set the HttpOnly session cookie |
| `POST` | `/auth/logout` | Clear the session cookie |
| `GET` | `/auth/me` | Current authenticated profile |
| `PATCH` | `/auth/me` | Update full name, email, or avatar color |
| `POST` | `/auth/change-password` | Change the current password |
| `GET` | `/health` | Verifies the app and database connection |
| `GET/POST` | `/accounts` | List or create accounts |
| `GET/PATCH/DELETE` | `/accounts/{id}` | Read, update, or delete an account |
| `GET/POST` | `/categories` | List (`?kind=expense`) or create categories |
| `GET/PATCH/DELETE` | `/categories/{id}` | Read, update, or delete a category |
| `GET/POST` | `/transactions` | Filter with `search`, `type`, `currency`, `category_id`, `account_id`, `start_date`, `end_date`, `limit`, `offset` |
| `POST` | `/transactions/bulk-delete` | Delete up to 200 transactions by ID and reverse their account-balance effects atomically |
| `GET/PATCH/DELETE` | `/transactions/{id}` | Read, edit, or delete a transaction |
| `GET/POST` | `/budgets` | List for `?month=YYYY-MM&currency=USD` with spent totals, or create a budget |
| `GET/PATCH/DELETE` | `/budgets/{id}` | Read, update, or delete a budget |
| `GET` | `/dashboard/summary` | Balance, monthly income/expenses, recent transactions, spending by category, and budget totals for `?currency=USD\|CLP` |
| `GET` | `/dashboard/cashflow` | `?period=week\|month\|year&currency=USD\|CLP` grouped cash-flow points |

Transaction list responses include an `X-Total-Count` header for pagination.

### Example requests

Authenticate first and keep the cookie in a local jar:

```bash
curl -c cookies.txt -X POST http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email": "jamie@quesito.app", "password": "quesito123"}'

# Add a CLP transaction
curl -b cookies.txt -X POST http://localhost:8000/api/v1/transactions \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "Almuerzo",
    "amount": 12000,
    "type": "expense",
    "currency": "CLP",
    "account_id": 1
  }'

# Search expenses this month
curl -b cookies.txt 'http://localhost:8000/api/v1/transactions?type=expense&search=coffee&limit=20&currency=USD'

# Dashboard totals for November 2026 in CLP
curl -b cookies.txt 'http://localhost:8000/api/v1/dashboard/summary?month=2026-11&currency=CLP'

# Yearly CLP cash flow
curl -b cookies.txt 'http://localhost:8000/api/v1/dashboard/cashflow?period=year&currency=CLP'
```

## Migrations

```bash
# Apply all migrations
alembic upgrade head

# Create a migration after changing app/models.py
alembic revision --autogenerate -m "describe the change"

# Roll back one revision
alembic downgrade -1
```

The first migration creates the core finance tables. Later migrations add multi-currency fields and users/ownership. `alembic/env.py` reads `DATABASE_URL` from `.env`, so there is no separate database URL to maintain.

## Seed data

`python -m app.seed` is idempotent: it creates the demo user if missing, and skips finance data if the account already exists. It creates demo accounts, categories, current-month budgets, and transactions that match the frontend dashboard.

Demo credentials:

```text
jamie@quesito.app / quesito123
```

Change the password from the profile dialog after the first login. Existing rows are assigned to this demo user by the users migration.

## Authentication notes

- Sessions are signed with `SECRET_KEY` and stored in an HttpOnly, SameSite=Lax cookie.
- The frontend must send requests with credentials included (already handled by its API client).
- Use HTTPS and `COOKIE_SECURE=true` in production.
- Add CSRF protection if you expose cookie-authenticated writes across sites.
- Registration creates the initial category set so a new workspace is usable immediately.

## Tests and lint

```bash
pytest -q
ruff check .
```

Tests use an in-memory SQLite database so they run without Docker. Development and production use PostgreSQL.

## Connecting the frontend

Point the Next.js app at this API, for example:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

The backend already allows requests from `http://localhost:3000`. Add other origins to `CORS_ORIGINS`.

## Project layout

```text
be-finanzas/
├── alembic/
│   ├── env.py
│   └── versions/
├── app/
│   ├── config.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   ├── seed.py
│   ├── utils.py
│   └── routers/
├── tests/
├── alembic.ini
├── docker-compose.yml
├── Makefile
└── pyproject.toml
```

# Client Acquisition Platform

A full-stack lead-generation and CRM system: capture and score leads, discover new
ones from the web, manage a sales pipeline, run AI-assisted outreach, and analyze
conversions. Backend is FastAPI + SQLAlchemy; frontend is React + Vite + Tailwind;
AI runs on Google Gemini; automation is webhook-based via n8n.

---

## Contents

- [Architecture](#architecture)
- [Project structure](#project-structure)
- [Setup](#setup)
- [Running the app](#running-the-app)
- [Configuration](#configuration)
- [API overview](#api-overview)
- [Features](#features)
- [Automation (n8n)](#automation-n8n)
- [Production & scaling](#production--scaling)
- [Roadmap: web-search lead discovery](#roadmap-web-search-lead-discovery)
- [Troubleshooting](#troubleshooting)

---

## Architecture

| Layer      | Stack                                             |
| ---------- | ------------------------------------------------- |
| Frontend   | React + Vite + TypeScript + Tailwind CSS + Recharts |
| Backend    | FastAPI + SQLAlchemy + Pydantic + JWT auth        |
| AI         | Google Gemini (`GEMINI_API_KEY`)                  |
| Database   | PostgreSQL 16 (SQLAlchemy; swappable via `DATABASE_URL`) |
| Automation | n8n (webhooks)                                    |
| Optional   | Redis (cache/rate-limit), Celery (background jobs) |

The frontend (port 5173) calls the backend directly at `http://localhost:8000`;
CORS is configured to allow it.

---

## Project structure

```
Lead-Generation-System/
├── backend/
│   ├── app/
│   │   ├── api/            # Route handlers (auth, leads, analytics, ai, platforms, scrapers…)
│   │   ├── core/           # Config, security, cache, rate limiting, Celery
│   │   ├── database/       # DB session & initialization
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/       # Business logic (web search, scraping, analytics, AI)
│   │   ├── integrations/   # Apollo, Proxycurl/LinkedIn, Google, n8n
│   │   └── tasks/          # Celery background tasks
│   ├── alembic/            # Schema migrations (the source of truth)
│   ├── setup_database.py   # Migrate + seed
│   ├── requirements.txt
│   └── .env                # Local config (created on first setup)
├── frontend/
│   └── src/
│       ├── components/     # Reusable UI (Sidebar, Button, TierMeter, StatReadout, Icon…)
│       ├── pages/          # Route pages
│       ├── services/       # API clients (axios)
│       ├── hooks/          # React Query hooks
│       └── types/          # TypeScript types
└── automation/workflows/   # n8n workflow templates
```

---

## Setup

**Prerequisites:** Python 3.10+ (repo currently runs 3.14), Node 18+, and Docker
(for Postgres — or point `DATABASE_URL` at an instance you already run). There is
a single virtual environment: `backend/.venv`.

### Database

Either point the app at a Postgres you already run, by setting one line in
`backend/.env`:

```env
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/leadgendb
```

The database itself has to exist (`CREATE DATABASE leadgendb;`); the app creates
everything inside it. Bare `postgres://` and `postgresql://` URLs are rewritten
onto the psycopg2 driver automatically, so paste-in URLs from hosted providers
work as-is.

Or start a throwaway one with Docker:

```powershell
docker compose up -d                # Postgres 16 on localhost:5432
```

The compose defaults (`postgres` / `postgres` / `lead_generation`) match the
`POSTGRES_*` defaults in `backend/app/core/config.py`, so that path needs no
configuration at all. Data lives in the `postgres_data` volume and survives
`docker compose down`; add `-v` to wipe it. If port 5432 is already taken by a
locally-installed Postgres, see [Troubleshooting](#troubleshooting).

### Backend

```powershell
cd backend
py -3 -m venv .venv                 # only if backend\.venv is missing
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python setup_database.py            # run migrations, then seed
```

**This step is required** — the API refuses to start against a database with no
schema, and tells you so. It does not create tables itself: every uvicorn worker
runs startup, so N workers would race on `CREATE TYPE` and on inserting the same
seed rows. Schema belongs to the migrations, in one place.

`setup_database.py` is idempotent — re-run it any time. Add API keys to
`backend/.env` to unlock AI and web-search features — see
[Configuration](#configuration).

### Schema changes

The schema lives in `backend/alembic/versions/`. After editing a model:

```powershell
python -m alembic revision --autogenerate -m "what changed"
python -m alembic upgrade head          # or just: python setup_database.py
python -m alembic check                 # confirms models and schema agree
```

Read the generated file before applying it. Autogenerate does not detect
everything — notably, it will not add a value to an existing PostgreSQL ENUM, so
a new `LeadStatus` member needs a hand-written
`op.execute("ALTER TYPE leadstatus ADD VALUE 'X'")`. Without it the app starts
fine and then fails at runtime with `invalid input value for enum`.

### Timestamps

Every timestamp column is `TIMESTAMP WITH TIME ZONE`, and the pool pins each
session to UTC, so the API always serialises `...Z` no matter what timezone the
server runs in. Record times with `utcnow()` from `app/core/time_utils.py` —
never `datetime.utcnow()`, which returns a *naive* value that silently compares
and subtracts against local-time datetimes (and is deprecated as of Python 3.12).
New `DateTime` columns need `timezone=True`.

### Frontend

```powershell
cd frontend
npm install
```

---

## Running the app

Start the backend first, then the frontend, in two terminals.

**Terminal 1 — backend**

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
$env:PYTHONIOENCODING = "utf-8"     # required on Windows — console logs use emoji
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — frontend**

```powershell
cd frontend
npm run dev
```

Open **http://localhost:5173** and sign in:

| Role  | Email             | Password |
| ----- | ----------------- | -------- |
| Admin | admin@example.com | admin123 |
| Sales | sales@example.com | sales123 |

Other URLs: API root `http://localhost:8000` · Swagger `http://localhost:8000/docs`
· Health `http://localhost:8000/health`. Stop either process with **Ctrl+C**.

---

## Configuration

All settings live in `backend/.env`. Only two are required to boot:

```env
JWT_SECRET=change-me
N8N_WEBHOOK_URL=http://localhost:5678/webhook/lead   # placeholder is fine if unused
```

The database connection defaults to the local Docker Postgres. Override the
parts you need, or set `DATABASE_URL` to bypass them entirely:

```env
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=lead_generation
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres

# Takes precedence over everything above. `postgres://` and `postgresql://`
# URLs are rewritten onto the psycopg2 driver automatically.
# DATABASE_URL=postgresql+psycopg2://user:pass@host:5432/dbname
```

Optional integrations (each feature stays disabled until its key is set):

```env
# AI (lead analysis, email generation, AI search)
AI_PROVIDER=gemini
GEMINI_API_KEY=                 # https://makersuite.google.com/app/apikey

# Web-search lead discovery
GOOGLE_API_KEY=                 # https://console.cloud.google.com/apis/credentials
GOOGLE_SEARCH_ENGINE_ID=        # https://programmablesearchengine.google.com/

# Enrichment / import platforms
APOLLO_API_KEY=                 # https://apollo.io → Settings → API
PROXYCURL_API_KEY=              # https://nubela.co/proxycurl  (LinkedIn data)
RAPIDAPI_KEY=                   # https://rapidapi.com/hub  (Yelp business search)

# Optional infra (see Production & scaling)
REDIS_HOST=localhost
CELERY_BROKER_URL=redis://localhost:6379/1

# Connection pool (Postgres only). Per process — see Production & scaling.
DB_POOL_SIZE=5
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30              # seconds to wait for a free connection
DB_POOL_RECYCLE=1800            # drop connections older than 30 min
DB_ECHO=false                   # log every statement
```

---

## API overview

Routes are served at the root (no `/api` prefix). Full interactive reference at
`/docs`.

| Method | Path                          | Purpose                              |
| ------ | ----------------------------- | ------------------------------------ |
| POST   | `/auth/login`                 | Log in → access + refresh tokens     |
| GET    | `/leads`                      | List leads                           |
| POST   | `/leads`                      | Create lead (fires n8n webhook)      |
| GET/PUT/DELETE | `/leads/{id}`         | Read / update / delete a lead        |
| POST   | `/leads/import/bulk`          | Bulk import with dedup + batch id    |
| GET    | `/analytics/overview`         | Conversion rate, counts, time series |
| POST   | `/ai/analyze-lead`            | AI lead quality assessment           |
| POST   | `/ai/search-leads`            | Natural-language lead search         |
| POST   | `/ai/find-web-leads`          | Discover new companies from the web  |
| POST   | `/platforms/google/search`    | Google Custom Search import          |

Authenticated requests send `Authorization: Bearer <access_token>`.

---

## Features

**Lead management** — 0–100 scoring by source and company size; high-intent
detection (60+); 7-stage pipeline (`NEW → CONTACTED → QUALIFIED → DEMO_BOOKED →
PILOT → CONVERTED/LOST`); per-lead activity timeline.

**AI (Gemini)** — lead quality analysis, pain-point categorization, personalized
email generation, next-action recommendations, natural-language lead search, and
advanced tools (email sequences, objection handling, competitive intel).

**Lead discovery & import** — web search (Google Custom Search + scraping),
platform integrations (Apollo, Proxycurl/LinkedIn, Yellow Pages, Google Maps,
GitHub, Reddit, and job/freelance feeds), CSV bulk import with deduplication by
email/`source_id` and batch tracking.

**Web scrapers** — build reusable CSS-selector scrapers per site, run them (with
optional pagination), and auto-import results as leads.

**Analytics** — conversion by source, lead-score distribution, conversion by
score range, leads over time, and pipeline-stage breakdown (Recharts).

**Multi-tenant** — tenant model with subscription plans, role-based access
(Owner/Admin/Member/Viewer), per-tenant data isolation, and AI usage quotas.

---

## Automation (n8n)

Templates live in `automation/workflows/`. Import them via n8n
(**Workflows → Import from File**), activate, then set `N8N_WEBHOOK_URL` in
`backend/.env` to the webhook URL n8n gives you.

| Workflow             | Trigger                        | Actions                                        |
| -------------------- | ------------------------------ | ---------------------------------------------- |
| `lead_created`       | Webhook on lead creation       | Welcome email, notify sales, schedule follow-up |
| `lead_follow_up`     | Scheduled (every 24h)          | Send follow-ups, update status                 |
| `lead_converted`     | Webhook on status → CONVERTED  | Customer welcome, notify team, sync CRM        |

`lead_created` payload:

```json
{ "event": "lead_created", "lead_id": 1, "name": "John Doe",
  "email": "john@example.com", "phone": "+1234567890", "source": "website" }
```

Function nodes ship with placeholder logic — wire them to real services (SendGrid,
Slack, your CRM, Telegram) as needed. Telegram is a free, simple choice for reply
notifications: create a bot via **@BotFather**, get your chat id from
**@userinfobot**, and configure the Telegram node with the bot token + chat id.

---

## Production & scaling

The backend includes optional high-scale features, all configured via `.env`:

- **Rate limiting** (`app/core/rate_limit.py`) — Redis-backed, per-endpoint limits.
- **Caching** (`app/core/cache.py`) — Redis with automatic in-memory fallback, TTL,
  and pattern invalidation.
- **Background tasks** (Celery, `app/tasks/`) — scraper runs, AI processing, bulk
  enrichment, periodic cleanup.
- **GZip compression**, **Prometheus metrics** (`/metrics`), **health** (`/health`).
- **Database indexes** — declared on the models (`__table_args__`), so migrations
  and `alembic check` both see them.

Running with the full stack:

```powershell
# 1) Redis (Docker)
docker run -d -p 6379:6379 redis:latest

# 2) Celery worker
cd backend; .\.venv\Scripts\Activate.ps1
celery -A app.core.celery_app worker --loglevel=info --pool=solo

# 3) FastAPI (multiple workers)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

For higher scale: point `DATABASE_URL` at a managed Postgres with a read replica,
add a Redis cluster, run multiple FastAPI instances behind a load balancer, and
serve static assets from a CDN.

Size the pool against the server's `max_connections` (Postgres defaults to 100).
Every process opens its own pool, so the real ceiling is
`(uvicorn workers + celery workers) × (DB_POOL_SIZE + DB_MAX_OVERFLOW)`. At the
defaults (5 + 10) that's 15 per process — 4 web workers and 2 Celery workers come
to 90, which fits. Raise the defaults and you need to raise `max_connections` or
put PgBouncer in front. Celery's prefork children get fresh connections via a
`worker_process_init` hook (`app/core/celery_app.py`); without it, forked
children would share the parent's sockets and corrupt the wire protocol.

---

## Roadmap: web-search lead discovery

A planned redesign turns web search from "find a domain, scrape any email" into a
tiered pipeline that returns named decision-makers.

**Pipeline:** build targeted queries with Gemini → discover candidate domains via
Google Custom Search (paginated, deduped) → qualify each domain for fit with Gemini
→ enrich to a named contact, trying **Apollo → Hunter.io → website scrape** in
order → verify the email.

**Result tiers** (no qualified company is ever dropped):

| Tier | Contains                                      | Source                   |
| ---- | --------------------------------------------- | ------------------------ |
| A    | Named person + title + verified email         | Apollo / Hunter          |
| B    | Named person or role email, verified          | Hunter / scrape + verify |
| C    | Qualified company + best-effort scraped email | Website scrape           |

Every stage degrades gracefully (missing key or API error falls through to the next
option), so a run always returns a usable, mixed-tier batch. Each lead stores its
`quality_tier` for sorting and prioritization.

---

## Troubleshooting

- **`UnicodeEncodeError` on startup** — set `$env:PYTHONIOENCODING = "utf-8"` before
  running uvicorn (Windows console can't encode the emoji in log output).
- **SQLAlchemy `TypingOnly` assertion** — stale dependency for your Python version.
  Run `pip install -r requirements.txt` (needs SQLAlchemy ≥ 2.0.41).
- **`uvicorn` not recognized** — the venv isn't active. Run
  `.\.venv\Scripts\Activate.ps1`, or call `.\.venv\Scripts\uvicorn.exe …` directly.
- **Activation blocked** — run once per terminal:
  `Set-ExecutionPolicy -Scope Process Bypass`, then activate again.
- **Frontend can't reach the API** — confirm the backend is up on port 8000.
- **`could not connect to server` / `connection refused`** — Postgres isn't up.
  Run `docker compose up -d` from the repo root and check `docker compose ps`.
- **`password authentication failed for user "postgres"`** — usually means another
  Postgres already owns port 5432 (a locally-installed service will), so you're
  talking to that one instead of the container. Check with
  `netstat -ano | findstr :5432`. Either stop the local service, or move the
  container: put `POSTGRES_HOST_PORT=5433` in a repo-root `.env` and
  `POSTGRES_PORT=5433` in `backend/.env`, then `docker compose up -d`.
- **Want a clean database** — `python setup_database.py --drop` (drops every table
  and ENUM type, re-migrates, reseeds; add `--yes` to skip the prompt), or
  `docker compose down -v` to delete the volume.
- **`Database is reachable but has no schema`** — run `python setup_database.py`.
  The API no longer creates tables on startup.
- **`has tables but no alembic_version`** — the database predates the migrations.
  Either `python setup_database.py --drop` to rebuild, or `--stamp` to adopt it
  as-is if you're confident it already matches the latest migration.
- **AI features disabled** — set `GEMINI_API_KEY` in `.env` and restart; verify at
  `http://localhost:8000/ai/status`.
- **Port 5173 in use** — stop the other process or run `npm run dev -- --port 5174`.

---

## License

MIT.

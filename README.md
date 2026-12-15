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
- [Scraper validation](#scraper-validation)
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

## Scraper validation

The scraping / data-collection module is exercised against free, legally
scrapable sources by a repeatable harness:

```powershell
cd backend
python validate_scrapers.py            # all suites
python validate_scrapers.py --suite books
python validate_scrapers.py --list
```

It prints records attempted, records parsed, per-field accuracy, duplicate
count (measured with the same identity function the importer uses), and every
error encountered — then deliberately breaks things to confirm failures
surface rather than vanish. Exit code is non-zero if any suite falls below 90%
accuracy or reports an error, so it works in CI.

### Last run

| Source | Type | Attempted | Parsed | Coverage | Verified | Duplicates | Errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| books.toscrape.com | structured test site, 3 pages | 60 | 60 | 100% | 5/5 exact | 0 | 0 |
| quotes.toscrape.com | second DOM shape, 3 pages | 30 | 30 | 100% | — | 0 | 0 |
| Google Places API | maps-based, live business data | 20 | 20 | 98.3% | 20/20 structural | 0 | 0 |
| open dataset (bulk CSV) | bulk structured data | 249 | 249 | 100% | — | 0 | 0 |

Google Places is the live-data suite. Its per-field numbers are the interesting
ones: `name` and `address` 100%, `phone` 19/20 (one business lists none),
`website` 18/20, `email` **0/20** — Google Places does not return email
addresses at all, by design. Verification there is structural rather than
exact-match, since live listings change: every phone that is present must
parse as a real number, and every address must be in the city searched.

Two different measurements, deliberately named apart:

- **Coverage** is *did the selector produce a value*. It counts required fields
  only — an absent optional field is a correct result, and scoring it as a hit
  would inflate the number. Coverage cannot tell a right value from a wrong
  one.
- **Ground truth** is exact-match against hand-verified records. This is what
  actually protects the extraction: a mis-decoded `Â£51.77` passes coverage and
  fails ground truth.

Duplicates are cross-checked two ways — with the importer's own identity
function, and against an independent per-suite uniqueness invariant
(`distinct_by`), so the metric isn't just testing a function with itself.

Failure probes, all reported rather than swallowed: 404 → `http_404`,
unresolvable host → `dns`, internal/loopback address → `blocked_address`. A
selector that matches nothing yields 0 records and no error, which is correct —
that is an empty page, not a failure.

### Known edge cases

- **Truncated text.** A site may render a shortened label and keep the full
  value in an attribute (books.toscrape.com truncates `h3 > a` with an
  ellipsis). Use `selector @attribute` — e.g. `h3 a @title`. `[href]` and
  `[src]` also still work.
- **A "natural key" that isn't unique.** quotes.toscrape.com repeats one
  author link across every quote by that author. Deduping on that link alone
  collapsed 30 distinct records into 20. `assign_identities` detects a
  repeated key within a batch and disambiguates with a content hash.
- **Character encoding.** These pages serve UTF-8 with no charset in the
  `Content-Type` header, so `requests` falls back to ISO-8859-1 and
  `response.text` yields `Â£51.77`. The scraper parses `response.content` and
  lets BeautifulSoup sniff the encoding, which gives `£51.77`.
- **Quoted CSV fields.** `"Acme, Inc."` is common in Apollo and Sales
  Navigator exports. Splitting on commas shifts every later column; the import
  panel uses a real RFC 4180 parser (`frontend/src/lib/csv.ts`).
- **Header collisions.** `Company Name` must not be read as the person's name.
  Column matching tries exact names before substrings.
- **Records with no contact details.** The `leads` table requires an email, so
  one is synthesised per record (`scraped+<hash>@<source-domain>`). It is
  unique per record — a single shared placeholder collided on the email index
  and dedup discarded every row after the first.
- **Pagination loops.** A "next" link pointing back at an already-scraped page
  would repeat its records forever; visited URLs are tracked and the run stops
  with `pagination_loop`.
- **Pagination stopping short.** A run that gets fewer pages than requested is
  marked `partial` with `pagination_exhausted`, never `completed`. A site
  redesign that breaks the pagination selector is indistinguishable from a
  listing that simply ended, so both are surfaced rather than assumed benign.
- **Internal addresses.** `target_url` is operator-supplied and fetched
  server-side, so hosts resolving to loopback, link-local, private or reserved
  ranges are refused with `blocked_address` before any request is made —
  otherwise a scraper aimed at `169.254.169.254` would put cloud instance
  credentials into `run.results`.
- **Volatile columns.** Record identity hashes only identifying fields (name,
  email, company, title, position, location). Hashing the whole row meant a
  price change produced a new identity and therefore a duplicate lead.
- **A stray quote in a CSV.** `5" pipe` is not valid RFC 4180, but real files
  contain it. A quote only opens a quoted field at field start; elsewhere it is
  literal. An *unterminated* quote raises rather than silently swallowing the
  rest of the file.
- **Rate limits.** `429`/`503` trigger one back-off honouring `Retry-After`
  (capped at 30s); still throttled after that is reported as `rate_limited`.
- **robots.txt.** Checked before the first request; a disallowed path stops the
  run with `disallowed_by_robots`. Pass `WebScraperService(respect_robots=False)`
  only for a site you control.
- **JS-rendered pages.** Not supported — this is a plain HTTP + HTML parser
  with no browser engine. A page that builds its list client-side returns 0
  records and no error, which is indistinguishable from an empty page. Check a
  new source with `POST /scrapers/test` first; it reports per-field coverage.
- **CAPTCHAs / bot walls.** Surface as `blocked` (401/403). There is no bypass,
  by design.

### Google Places

Set `GOOGLE_API_KEY` in `backend/.env` and the maps-based suite runs
automatically; without it, it is skipped with a note rather than failing.

```powershell
python validate_scrapers.py --suite places
```

Two things worth knowing before pointing it at volume:

- **It costs quota per record.** The integration issues one Text Search plus
  one Place Details call *per business*, so 60 results is 61 billed calls.
  Google's free monthly credit absorbs testing comfortably, but a scheduled
  job at scale will not be free.
- **There are never any emails.** Places returns name, address, phone,
  website, rating and category — not contact addresses. Since `leads.email` is
  required, the importer generates a unique placeholder derived from the
  business's own website domain (`scraped+<hash>@theirdomain.com`) and marks
  the record `extra_data.email_is_placeholder = true`. Filter on that before
  any outreach — those addresses do not receive mail. The business website is
  in `extra_data.website` for enrichment.

`GOOGLE_SEARCH_ENGINE_ID` is a separate value and is still unset, so the
Custom Search web-discovery feature remains off. OpenCorporates is untested —
no key configured.

### Synthetic contact addresses

Most free platforms publish no email address. Where one is genuinely found on
the page it is used; otherwise the record gets
`<platform>+<hash>@no-contact.example.com`. `example.com` is reserved by
RFC 2606, so those addresses cannot be delivered anywhere. Use
`is_synthetic_email()` (or check the domain) to exclude them before outreach.

This replaced two earlier behaviours, both of which lost or endangered data:

- **One shared constant per platform** (`contact@upwork.client`,
  `jobs@remoteok.contact`) — identical for every record, so deduplicating on
  email meant only the *first* lead of each search survived and the rest were
  discarded as duplicates.
- **An address guessed from the company name** (`jobs@{company}.com`). When the
  guess was malformed the lead failed validation and was dropped — a real
  search produced `jobs@notion|engineer,desi.com` and 21 similar. When the
  guess happened to look valid it was worse: a deliverable address at a real
  company that never opted in.

Related: `source_id` now accepts an integer. Several platforms return numeric
ids (dev.to sends `user_id: 802311`) and pydantic v2 does not coerce int to
str, so every one of those leads was rejected on import.

### Platform availability

| Platform | Status | What it needs |
| --- | --- | --- |
| Google Places | working | `GOOGLE_API_KEY` |
| Dev.to, Hacker News, GitHub, Product Hunt, Dribbble | working | nothing |
| WeWorkRemotely, RemoteOK, Upwork, Freelancer | working (RSS) | nothing |
| Google Custom Search | needs setup | `GOOGLE_SEARCH_ENGINE_ID` **and** the Custom Search API enabled in Google Cloud |
| Reddit | needs credentials | `REDDIT_CLIENT_ID` / `REDDIT_CLIENT_SECRET` — free "script" app at reddit.com/prefs/apps |
| Yellow Pages | disabled | Blocks automated access (403) from any address. Needs a residential proxy or an official API. |

Anything not `configured` is left out of the default search list rather than
attempted and failed on every run. Failures that do happen are returned in
`platform_errors` on the search response, classified as `blocked`,
`not_found`, `rate_limited`, `timeout` or `unreachable` — they used to reach
only the server console, so a search could report success while several of its
sources were blocked.

### Job boards produce one lead per company

WeWorkRemotely, RemoteOK, Upwork and Freelancer return job *postings*. Mapping
each posting to a lead gave the same company several times, each with an
invented contact called "Hiring Manager at <company>" — not a person, and not
several prospects. `collapse_job_postings()` groups by company: the lead is the
company, and its open roles are collected in `extra_data.open_roles` with a
`role_count`. Several openings at once is a stronger buying signal than one, so
the grouping keeps information rather than discarding it.

### Keys in .env reach the integrations

`app/__init__.py` calls `load_dotenv()` at package import. This is load-bearing,
not decoration: pydantic-settings reads `.env` into the `Settings` object but
does **not** export to the process environment, while every platform
integration reads its key with `os.getenv("APOLLO_API_KEY")` and friends. Until
this was added, no API key written to `.env` ever reached any integration —
they only worked if you had exported the variable in your shell first, which is
why `GoogleMapsIntegration` reported itself disabled with a valid key sitting in
the file. Declaring each key on `Settings` is not an alternative: several are
documented in `.env.example` but are not `Settings` fields, and `extra =
"ignore"` drops them.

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

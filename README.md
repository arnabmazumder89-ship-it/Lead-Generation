# Global Startup Radar

A private, single-user tool that finds startup work open to someone in India,
shows the evidence for each match against your CV, and drafts a message for you
to review. It runs on your own computer and **has no code that sends messages**.

[What is built](#what-is-built) lists how much of the plan exists today.

## Set up

You need Python 3.10+, Node 18+ and Postgres (your own, or `docker compose up -d`).

```powershell
cd backend
py -3 -m venv .venv                      # only the first time
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env                   # only if you have no .env; then set JWT_SECRET
python setup_database.py                 # creates the database and your account
uvicorn app.main:app --port 8000
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev                              # http://127.0.0.1:5173
```

To try it offline, choose **Load demo jobs** on the overview and paste
`backend/fixtures/sample_cv.txt` into the Profile page. Demo data is labelled
and can never be exported.

## How it works

1. **Profile.** Paste your CV. The app lists the skills it literally names, and
   you confirm or reject each one. Only confirmed skills are ever used.
2. **Discover.** Search Hacker News hiring posts or the web, import a CSV, or add a company's Greenhouse,
   Lever or Ashby board or a single job yourself. Results are only links
   to review, best matches first; nothing is scored until you add it. Boards stay off until you confirm you have checked the source's terms.
3. **Opportunities.** Fixed rules decide whether the job is open to India and
   fits your hours, quoting the words they relied on. If the posting does not
   say, the answer is "unknown". Restrictions always win over "remote".
4. **Draft.** Write from a template, or with a local Ollama model. Drafts that
   mention a skill you have not confirmed are rejected.
5. **Export.** The server refuses until every check passes: country and
   hours confirmed, posting read from its source within 7 days, and no "do not contact" mark.

The score is a fixed weighted sum (`backend/app/services/scoring.py`): skills 35,
country 20, hours 20, seniority 10, source quality 10, freshness 5.
Matching fewer than three skills lowers the skills part. It only
ranks jobs. It never overrides eligibility.

## Settings (`backend/.env`)

| Name | Default | Purpose |
|---|---|---|
| `DATABASE_URL` or `POSTGRES_*` | `radar` on localhost | Database |
| `JWT_SECRET` | required | Signs the login cookie |
| `DISCOVERY_ENABLED` | `false` | Allows internet access. Off, nothing is fetched |
| `OLLAMA_MODEL` | `gemma4:12b` | Local model for drafts. Cloud models are refused |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Must be this machine |
| `SEARXNG_URL` | empty | Your own SearXNG. Must be this machine |

## Search

**Himalayas** searches [their](https://himalayas.app) public API for contract and
part-time jobs open worldwide or to India. Jobs naming one of your skills go
straight to Opportunities. Their terms ask you to apply through the link they
give and not to pass the jobs on to other sites.

**Hacker News** searches the last three "Who is hiring?" threads through its
public API. It needs only `DISCOVERY_ENABLED=true`. The fixed rules sort the
posts, so ones that rule you out go to the bottom. Older posts may be filled.

**Worth a pitch** reads the same threads for remote companies that need at least
two of your confirmed skills, even if they advertise a full-time job. It leaves
out posts that name countries you can't work from. **Write a pitch** re-reads the
post and drafts an offer of contract help. Hours and an unstated country don't
block exporting a pitch, because the message asks about them. Every other check
still applies, and you send it yourself.

**Daily searches** repeat once a day while the backend is running. Saved jobs from
Himalayas and Hacker News are rechecked daily and closed when they are gone.
Job boards you turned on are read daily as well. To stop one, remove the search
or turn the board off.

### Web search

This is optional and less dependable. It runs through your own copy of
[SearXNG](https://docs.searxng.org/), which passes your search words to
DuckDuckGo and Mwmbl. Free engines often refuse automated searches, and `site:`
searches usually return nothing. Each engine has its own terms; check them and
remove any you may not use in `configs/searxng/settings.yml`.

1. Put a random value in `.env` in the main folder (not `backend`):
   `SEARXNG_SECRET=` followed by the output of
   `python -c "import secrets; print(secrets.token_hex(32))"`
2. Run `docker compose up -d searxng`
3. In `backend/.env`, set `SEARXNG_URL=http://127.0.0.1:8888` and
   `DISCOVERY_ENABLED=true`, then restart the backend.

## Filters

Opportunities can be filtered by date, hours, pay, country and company. By default
it shows three jobs per company and leaves out AI-training gigs (rating or
labelling data for AI models); the page shows how many were left out. Pay is
compared in US dollars only, and jobs that don't state it always show.

## CSV import

The first line names the columns. `company` and either `url` or `website` are
required; `title`, `location`, `employment_type` and `description` are optional.

- With a title and description, the row becomes a job, marked as not verified.
- A Greenhouse, Lever or Ashby link becomes a job board, turned off.
- Anything else becomes a link to review.

## Tests

```powershell
cd backend
python -m pytest tests          # uses a throwaway radar_test database
cd ..\frontend
npm run build                   # type check and build
```

After changing `backend/app/models.py`, run
`python -m alembic revision --autogenerate -m "what changed"`, read the file it
writes, then `python setup_database.py`.

## What is built

| Spec phase | State |
|---|---|
| 0 Foundation | Login, migrations, tests. No CI or full container setup |
| 1 Discovery | Greenhouse, Lever, Ashby, single jobs, durable queue. Himalayas, Hacker News, web search, CSV import, daily runs while the app is open |
| 2 Matching | CV skills, eligibility, evidence, score. Rules only; no model extraction or embeddings |
| 3 CRM and drafts | Versioned drafts, gated export. No contacts, company pages or dark theme |
| 4 Delivery | Not built |
| 5 Inbox and n8n | Not built |
| 6 Hardening | Audit log and fetch protection only. No retention, backups or isolated fetcher |

Known limits:

- AI drafts need enough free memory for the model. `gemma4:12b` needs about 9 GB; with less,
  it times out after five minutes. Use a smaller model or the template.
- Skills come from a fixed list in `backend/app/services/skills.py`. Add to it freely.
- Eligibility rules read English only.
- CVs are plain text. For PDF or Word, copy the text in.
- Logging out clears the cookie but does not revoke it on the server; it expires after 12 hours.

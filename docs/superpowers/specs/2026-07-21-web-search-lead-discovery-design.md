# Web Search Lead Discovery — Design

**Date:** 2026-07-21
**Status:** Approved design, ready for implementation planning
**Area:** `backend/app/services/web_search_service.py` and callers

## Problem

The current web-search lead-finding flow underperforms on three fronts the user cares about:

1. **Poor relevance / targeting** — queries are built by naive hardcoded keyword matching
   (`if "automation" in description ...`), surfacing wrong-fit sites.
2. **Too few leads / low yield** — Google Custom Search is capped at 10 results per query and
   only a single query is run; many results yield no usable contact.
3. **Bad contact extraction** — the flow finds a domain, then regex-scrapes whatever email it
   can off the page, so it returns generic `info@`/`sales@` addresses or nothing, never a named
   decision-maker.

Root cause: **discovery and people-enrichment are disconnected.** The codebase already has an
`ApolloIntegration.search_people(titles=[...])` (returns named decision-makers with titles +
emails) and a Proxycurl/LinkedIn integration in `app/integrations/platform_integrations.py`, but
`web_search_service.search_by_product_description` never uses them — it only scrapes generic
emails.

## Goal

Deliver **named decision-maker + verified email** leads from a web search when possible, while
**never dropping a qualified company**: when enrichment can't find a named contact, still return
the company with the best-effort scraped/verified email, labeled as a lower quality tier. One
search returns a **mix of tiers**.

## Non-goals

- Replacing the other platform integrations (YellowPages, GitHub, Reddit, Google Maps, etc.).
- Reworking lead scoring, the CRM pipeline, or the frontend (tier can feed scoring later).
- Building new paid subscriptions beyond optional, pay-per-use enrichment/verification keys.

## Approach

A multi-stage pipeline replacing `search_by_product_description`:

```
product_description + target_criteria
        │
   ① Query Builder (Gemini)      → 3–5 targeted search queries
        │
   ② Discovery (Google CSE)      → candidate domains (paginated, multi-query, deduped)
        │
   ③ Qualifier (Gemini)          → score each domain for fit; drop poor fits
        │
   ④ Enricher (tiered, per domain)
        ├─ Apollo.search_people(titles=[decision-maker titles])   → TIER A
        ├─ Hunter.io domain-search (fallback)                     → TIER A/B
        └─ website scrape (existing logic, fallback)              → TIER C
        │
   ⑤ Verifier                    → validate/verify emails
        │
   → leads tagged with quality_tier, imported in one batch
```

### Result tiers

Every qualified company yields a lead — none are dropped.

| Tier | What it has                                   | Source                     |
|------|-----------------------------------------------|----------------------------|
| A    | Named person + title + verified email         | Apollo / Hunter            |
| B    | Named person or role email, verified          | Hunter / scrape + verify   |
| C    | Qualified company + best-effort scraped email | website scrape             |

Each lead stores `quality_tier` (and enrichment source) in `extra_data` so the UI can sort/filter
and prioritize Tier A for outreach. When even scraping yields no email, the lead is still imported
as Tier C with `email = null` and flagged `needs_manual_contact`.

## Components

The pipeline orchestrator lives in a rewritten `web_search_service.py`. Each stage is an
independently testable unit.

### ① QueryBuilder (new — uses existing Gemini service)
- `build_queries(product_description: str, target_criteria: str | None) -> list[str]`
- Prompts Gemini for 3–5 diverse search queries (industry + intent variations).
- **Fallback:** the current keyword-concat logic if Gemini is unavailable or errors. Never
  hard-fails.

### ② DiscoveryService (refactor of current `search_google`)
- `discover(queries: list[str], max_domains: int) -> list[Candidate]`
  where `Candidate = {domain, url, title, snippet}`.
- Runs each query, paginates Custom Search via the `start` param to exceed 10 results, dedupes by
  domain. Keeps existing noise-site exclusions (`-site:reddit.com` etc.).

### ③ Qualifier (new — uses Gemini)
- `qualify(candidates: list[Candidate], product_description: str) -> list[QualifiedCandidate]`
  adding `fit_score` (0–100) + `reason`; drops candidates below `LEAD_QUALIFY_MIN_SCORE`.
- **Fallback:** pass-through all candidates if Gemini errors.

### ④ Enricher (new — orchestrates existing integrations)
- `enrich(candidate) -> EnrichedLead` with `quality_tier`.
- Tries in order, first non-empty wins, assigns tier accordingly:
  1. `ApolloIntegration.search_people(domain, titles=DECISION_MAKER_TITLES)` → Tier A
  2. Hunter.io domain-search → Tier A/B
  3. existing `extract_contact_info` scrape → Tier C
- Reuses the Apollo/Proxycurl integrations already in `platform_integrations.py`.
- `DECISION_MAKER_TITLES` = e.g. CEO, Founder, Owner, VP Sales, Head of Sales, VP Marketing,
  Director, CTO (final list a small constant).

### ⑤ EmailVerifier (new — small)
- `verify(email) -> VerifyResult{valid, reason}`.
- Hunter.io verify endpoint when key present; else free syntax + MX-record check.
- Downgrades tier if verification fails but keeps the lead.

### Orchestrator
- `WebSearchService.find_leads(product_description, target_criteria, limits) -> list[EnrichedLead]`
  runs ①→⑤ and returns tiered leads.
- Caller in `app/api/ai.py` (~line 604) swaps `search_by_product_description` for `find_leads`;
  the existing lead-building loop stays but reads `quality_tier`.

## Configuration

New settings in `app/core/config.py` (existing pydantic-settings pattern), all optional:

- `HUNTER_API_KEY: Optional[str] = None` — enables Hunter domain-search + verify (pay-per-use).
- `APOLLO_API_KEY` — already read via `os.getenv` in `platform_integrations.py`; surfaced in
  `Settings` for consistency, kept optional.
- Tunables with defaults: `LEAD_SEARCH_MAX_DOMAINS` (25), `LEAD_SEARCH_QUERIES_PER_RUN` (4),
  `LEAD_QUALIFY_MIN_SCORE` (50).

The pipeline detects what's configured and skips stages gracefully: no Hunter key → verify falls
back to MX check; no Apollo key → enrichment starts at Hunter/scrape.

## Error handling

Rule: **degrade, never crash a whole run.**

- Each stage is wrapped so one failure doesn't abort the pipeline. Gemini down → keyword-fallback
  queries / pass-through qualify. Apollo/Hunter error or empty → next tier. Scrape 403/timeout →
  Tier C, company-only, still imported (`email` may be null, flagged `needs_manual_contact`).
- **Per-domain isolation:** one bad domain is logged and skipped; the run continues (preserves
  current per-result behavior).
- **Rate limits:** reuse existing `time.sleep` pacing between scrapes; cap Custom Search calls per
  run to respect the 100/day free quota, logging when the cap is hit.

## Testing

TDD — tests written before each stage's implementation.

- **Unit tests** per stage with mocked HTTP/AI:
  - QueryBuilder: Gemini success path + keyword fallback path.
  - Discovery: pagination beyond 10 results + domain dedupe.
  - Qualifier: threshold filtering.
  - Enricher: tier-selection order (Apollo → Hunter → scrape).
  - EmailVerifier: valid / invalid / no-key MX path.
- **Tier-assignment tests:** assert correct `quality_tier` given which enrichment source returned
  data.
- **Integration test:** full `find_leads` run with all external calls mocked — asserts a
  mixed-tier batch comes back, and that **no exception escapes when every enrichment source fails**
  (the "still returns Tier C" guarantee).

## Open questions

None blocking. Final `DECISION_MAKER_TITLES` list and default tunable values can be finalized
during implementation.

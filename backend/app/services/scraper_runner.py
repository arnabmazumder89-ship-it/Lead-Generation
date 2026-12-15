"""Execute a saved scraper and import what it finds.

One implementation, shared by the HTTP endpoint and the Celery task. They
previously had separate copies that had drifted badly: the Celery copy built
`Lead(company=..., website=..., position=..., notes=...)`, none of which are
columns on the model, so it raised TypeError on the first record and wrote its
results to `run.scraped_data`, which is not a column either.
"""
import uuid
from collections import Counter
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlparse

from sqlalchemy.orm import Session

from ..core.time_utils import utcnow
from ..models.scraper import Scraper, ScraperRun
from ..schemas.lead import BulkLeadCreate, LeadCreate
from .lead_identity import content_hash, placeholder_email
from .lead_service import LeadService
from .web_scraper_service import ScrapeResult, WebScraperService

# Fields a scraped record might carry that map onto a real Lead column.
CONTACT_KEYS = ("link", "url", "profile_url", "email")


def natural_key(record: Dict[str, str], target_url: str) -> Optional[str]:
    """A key the page itself supplied, if there is one."""
    for key in CONTACT_KEYS:
        value = (record.get(key) or "").strip()
        if value:
            if value.startswith(("http://", "https://")) or "@" in value:
                return value
            return urljoin(target_url, value)
    return None


def record_identity(record: Dict[str, str], target_url: str) -> str:
    """A stable per-record key, used to dedupe across runs.

    Prefers a key the page gave us, falling back to the record's content. The
    same row scraped tomorrow yields the same id, so a repeat run skips it
    rather than inserting a second copy.

    Note this is only safe on its own when the natural key is unique per
    record — see assign_identities, which is what callers should use.
    """
    return natural_key(record, target_url) or f"{target_url}#{content_hash(record)}"


def assign_identities(
    records: List[Dict[str, str]], target_url: str
) -> List[str]:
    """Identity per record, disambiguated across the batch.

    A natural key is only a key if it is actually unique. On a page where one
    link serves several rows — quotes.toscrape.com repeats an author link for
    every quote by that author — using it alone made 30 distinct records
    collapse into 20, and dedup then discarded the other 10 as duplicates.
    Where a key repeats, the record's content hash disambiguates it.
    """
    keys = [natural_key(r, target_url) for r in records]
    counts = Counter(k for k in keys if k)
    repeated = {k for k, n in counts.items() if n > 1}

    identities = []
    for record, key in zip(records, keys):
        if key and key not in repeated:
            identities.append(key)
        elif key:
            identities.append(f"{key}#{content_hash(record)}")
        else:
            identities.append(f"{target_url}#{content_hash(record)}")
    return identities


def records_to_leads(
    records: List[Dict[str, str]], scraper: Scraper, batch_id: str
) -> List[LeadCreate]:
    """Map scraped rows onto LeadCreate, keeping the raw row for inspection."""
    leads: List[LeadCreate] = []
    identities = assign_identities(records, scraper.target_url)
    for record, identity in zip(records, identities):
        email = (record.get("email") or "").strip()
        if "@" not in email:
            email = placeholder_email(identity, scraper.target_url)

        leads.append(
            LeadCreate(
                name=record.get("name") or "Unknown",
                email=email,
                phone=record.get("phone") or "N/A",
                source=scraper.lead_source or "web_scraper",
                source_id=identity,
                import_batch_id=batch_id,
                company_size=None,
                extra_data={
                    "company_name": record.get("company", ""),
                    "scraper_id": scraper.id,
                    "scraper_name": scraper.name,
                    "scraped_at": str(utcnow()),
                    "target_url": scraper.target_url,
                    # Keep everything the selectors produced, including fields
                    # the Lead model has no column for.
                    "raw_data": record,
                },
            )
        )
    return leads


def execute_scraper_run(
    db: Session,
    scraper: Scraper,
    tenant_id: int,
    run: ScraperRun,
    max_pages: Optional[int] = None,
) -> ScrapeResult:
    """Run `scraper`, record the outcome on `run`, and import any leads.

    Commits. Returns the raw ScrapeResult so the caller can decide how to
    report it (HTTP status, Celery state, ...).
    """
    service = WebScraperService()
    outcome = service.scrape(
        url=scraper.target_url,
        selectors=scraper.selectors,
        pagination_enabled=scraper.pagination_enabled,
        pagination_selector=scraper.pagination_selector,
        max_pages=max_pages or scraper.max_pages,
    )

    # A run that hit a 404, a block or a rate limit is not "completed".
    # Recording it as completed is how a broken scraper looks healthy for weeks.
    # "partial" also covers a run that came back short on pages without an
    # outright failure — a pagination selector that stopped matching looks
    # exactly like a listing that ended, and the operator needs to see it.
    if outcome.hard_errors and not outcome.records:
        run.status = "failed"
    elif outcome.errors or outcome.short_pages:
        run.status = "partial"
    else:
        run.status = "completed"

    run.completed_at = utcnow()
    run.pages_scraped = outcome.pages_scraped  # actual, not requested
    run.leads_found = len(outcome.records)
    run.results = outcome.records
    run.error_message = (
        "; ".join(f"{e.kind}: {e.message}" for e in outcome.errors) or None
    )

    imported = 0
    if scraper.auto_import and outcome.records:
        batch_id = str(uuid.uuid4())
        # bulk_import_leads dedupes on email/source_id. The old per-record
        # create_lead loop had no dedup, so each re-run duplicated everything.
        import_result = LeadService.bulk_import_leads(
            db,
            BulkLeadCreate(
                leads=records_to_leads(outcome.records, scraper, batch_id),
                import_batch_id=batch_id,
                skip_duplicates=True,
            ),
            tenant_id,
        )
        imported = import_result.imported
        if import_result.errors:
            run.error_message = "; ".join(
                filter(None, [run.error_message, *import_result.errors[:5]])
            )

    run.leads_imported = imported

    scraper.total_runs += 1
    scraper.total_leads_found += len(outcome.records)
    scraper.total_leads_imported += imported
    scraper.last_run = utcnow()

    db.commit()
    db.refresh(run)
    return outcome

"""Clearly labelled sample postings, so the whole flow works offline."""
import json
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..models import Company, Opportunity, Source
from . import radar
from .adapters import Job
from .eligibility import JobFacts

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def load(db: Session) -> int:
    rows = json.loads((FIXTURES / "demo_jobs.json").read_text(encoding="utf-8"))
    for row in rows:
        source = db.scalar(select(Source).where(Source.kind == "demo", Source.board == row["id"]))
        if not source:
            company = radar.get_or_create_company(db, row["company"], f"https://{row['id']}.example", is_demo=True)
            source = Source(kind="demo", board=row["id"], company_id=company.id, enabled=False)
            db.add(source)
            db.flush()
        facts = JobFacts(row["title"], "\n".join(row["description"]), row["location"], row["workplace"], row["employment_type"])
        radar.ingest(db, source, Job(row["id"], f"https://{row['id']}.example/jobs/1", facts), "demo")
    radar.rescore(db, Opportunity.company_id.in_(select(Company.id).where(Company.is_demo)))
    return len(rows)


def remove(db: Session) -> None:
    db.execute(delete(Company).where(Company.is_demo))  # everything else cascades

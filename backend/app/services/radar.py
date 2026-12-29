"""Store postings, read evidence out of them, and score them."""
import hashlib
import re
from datetime import datetime, timedelta
from typing import Optional
from urllib.parse import urlparse

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..core.time_utils import utcnow
from ..models import (AuditEvent, Claim, Company, CvVersion, Document, Evidence, Match,
                      Opportunity, Profile, Run, Source)
from . import adapters, scoring
from .adapters import PARSER_VERSION, Job
from .eligibility import Finding, JobFacts, assess, is_ai_training
from .skills import find_requirements, find_skills

STALE_AFTER = timedelta(days=7)
CLOSE_AFTER_MISSES = 2


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def audit(db: Session, action: str, obj, **details) -> None:
    db.flush()  # assigns the id
    db.add(AuditEvent(action=action, object_type=obj.__tablename__, object_id=str(obj.id),
                      details=details or None))


def get_or_create_company(db: Session, name: str, website: Optional[str] = None, is_demo=False) -> Company:
    """Match on domain. Names alone never merge two real companies."""
    domain = (urlparse(website).hostname or "").removeprefix("www.").lower() or None if website else None
    company = db.scalar(select(Company).where(Company.canonical_domain == domain)) if domain else None
    if not company:
        company = Company(name=name, canonical_domain=domain, is_demo=is_demo)
        db.add(company)
        db.flush()
    return company


# ------------------------------------------------------------------ candidate

def current_cv(db: Session, profile: Profile) -> Optional[CvVersion]:
    return db.scalar(select(CvVersion).where(CvVersion.profile_id == profile.id)
                     .order_by(CvVersion.created_at.desc()).limit(1))


def confirmed_claims(db: Session, profile: Profile) -> list[Claim]:
    cv = current_cv(db, profile)
    return [c for c in cv.claims if c.status == "confirmed"] if cv else []


def save_cv(db: Session, profile: Profile, text: str) -> CvVersion:
    """Store a CV and propose the skills it literally names, all unconfirmed.

    A skill confirmed or rejected on the previous CV keeps that decision only
    if the new CV still names it.
    """
    old = current_cv(db, profile)
    decided = {c.skill: c.status for c in old.claims} if old else {}
    checksum = sha256(text)
    cv = db.scalar(select(CvVersion).where(CvVersion.profile_id == profile.id, CvVersion.checksum == checksum))
    if cv:
        cv.created_at = utcnow()  # re-uploading an older CV makes it current again
        for claim in cv.claims:
            claim.status = decided.get(claim.skill, claim.status)
    else:
        cv = CvVersion(profile_id=profile.id, checksum=checksum, parsed_text=text)
        for skill, m in find_skills(text).items():
            span = text[max(0, m.start() - 60):m.end() + 60].replace("\n", " ").strip()
            cv.claims.append(Claim(skill=skill, source_span=span, status=decided.get(skill, "pending")))
        db.add(cv)
    db.flush()
    return cv


# -------------------------------------------------------------------- ingest

def ingest(db: Session, source: Source, job: Job, trust: str) -> str:
    """Insert or refresh one posting. Returns created | updated | unchanged."""
    now, facts = utcnow(), job.facts
    # Postgres cannot store NUL, and a feed can contain one.
    facts.title, facts.description = facts.title.replace("\0", ""), facts.description.replace("\0", "")
    text = facts.text
    digest = sha256(text)
    doc = db.scalar(select(Document).where(Document.source_id == source.id, Document.canonical_url == job.url,
                                           Document.content_hash == digest))
    if not doc:
        doc = Document(source_id=source.id, canonical_url=job.url, content_hash=digest, text=text,
                       trust_level=trust, parser_version=PARSER_VERSION)
        db.add(doc)
        db.flush()
    opp = db.scalar(select(Opportunity).where(Opportunity.source_id == source.id,
                                              Opportunity.external_id == job.external_id))
    if not opp:
        outcome = "created"
        opp = Opportunity(source_id=source.id, company_id=source.company_id, external_id=job.external_id)
        db.add(opp)
    else:
        outcome = "unchanged" if opp.document_id == doc.id else "updated"
    opp.document_id, opp.canonical_url = doc.id, job.url
    opp.title, opp.description = facts.title, facts.description
    opp.location_raw, opp.workplace, opp.employment_type = facts.location, facts.workplace, facts.employment_type
    opp.pay_min, opp.pay_max = job.pay_min, job.pay_max
    opp.pay_currency, opp.pay_unit = job.pay_currency, job.pay_unit
    opp.published_at = job.published_at
    opp.last_verified_at, opp.missed_runs = now, 0
    if opp.status != "dismissed":
        opp.status = "open"
    db.flush()
    return outcome


def find_copy(db: Session, company: str, title: str, source: Optional[Source]) -> Optional[Opportunity]:
    """The same job, by company and title, already saved from somewhere else."""
    plain = lambda column: func.regexp_replace(func.lower(column), r"\W+", "", "g")
    name, heading = (re.sub(r"\W+", "", t.lower()) for t in (company, title))
    if not name or not heading:
        return None
    query = select(Opportunity).join(Company, Company.id == Opportunity.company_id).where(
        Opportunity.status.in_(("open", "dismissed")), plain(Company.name) == name, plain(Opportunity.title) == heading)
    return db.scalar((query.where(Opportunity.source_id != source.id) if source else query).limit(1))


def mark_missing(db: Session, source: Source, seen: set[str]) -> int:
    """After a successful, complete read of a board: close postings gone twice in a row."""
    closed = 0
    for opp in db.scalars(select(Opportunity).where(Opportunity.source_id == source.id, Opportunity.status == "open")):
        if opp.external_id not in seen:
            opp.missed_runs += 1
            if opp.missed_runs >= CLOSE_AFTER_MISSES:
                opp.status = "closed"
                closed += 1
    return closed


# ------------------------------------------------------------------- analyse

def analyse(db: Session, opp: Opportunity, profile: Profile, claims: list[Claim]) -> Match:
    facts = JobFacts(opp.title, opp.description, opp.location_raw, opp.workplace, opp.employment_type)
    doc = db.get(Document, opp.document_id)
    verdict = assess(facts, profile.max_hours_per_week, profile.full_time_allowed)
    requirements = find_requirements(doc.text)
    opp.geographic_status, opp.engagement_status = verdict.geography, verdict.engagement
    opp.ai_training = is_ai_training(opp.company.name, opp.title, opp.description)

    findings = verdict.findings + [Finding("skill", s, r["start"], r["end"]) for s, r in requirements.items()]
    have = {(e.purpose, e.start_offset, e.end_offset)
            for e in db.scalars(select(Evidence).where(Evidence.document_id == doc.id))}
    for f in findings:
        key = (f.purpose, f.start, f.end)
        if key not in have:
            have.add(key)
            db.add(Evidence(document_id=doc.id, purpose=f.purpose, note=f.note, start_offset=f.start,
                            end_offset=f.end, excerpt=doc.text[f.start:f.end]))

    confirmed = {c.skill for c in claims}
    components = {
        "skill_match": round(scoring.skill_match(requirements, confirmed), 4),
        "geographic_fit": scoring.GEOGRAPHY.get(verdict.geography, 0.0),
        "engagement_fit": verdict.engagement_fit,
        "seniority_fit": scoring.seniority_fit(opp.title),
        "signal_strength": scoring.SIGNAL[doc.trust_level],
        "freshness": scoring.freshness(opp.last_verified_at, utcnow()),
    }
    missing = [name for name, absent in {
        "Country eligibility is not stated": verdict.geography == "unknown",
        "Weekly hours or contract type is not clear": verdict.engagement == "unknown",
        "No known skills are named in the posting": not requirements,
        "You have not confirmed any CV skills": not claims,
        "Seniority is not clear from the title": components["seniority_fit"] == 0,
    }.items() if absent]

    match = db.scalar(select(Match).where(Match.opportunity_id == opp.id)) or Match(opportunity_id=opp.id)
    match.cv_version_id = claims[0].cv_version_id if claims else None
    match.score = scoring.fit(components)
    match.components, match.missing = components, missing
    match.requirements = [{"skill": s, "must_have": r["must_have"], "matched": s in confirmed}
                          for s, r in sorted(requirements.items(), key=lambda kv: (not kv[1]["must_have"], kv[0]))]
    match.scoring_version, match.computed_at = scoring.VERSION, utcnow()
    db.add(match)
    db.flush()
    return match


def queue_runs(db: Session, not_since: Optional[datetime] = None) -> int:
    """Queue one run per enabled source that isn't queued already, or that hasn't run since the given time."""
    waiting = Run.status.in_(("queued", "leased", "retry_wait"))
    recent = or_(waiting, Run.created_at > not_since) if not_since else waiting
    sources = db.scalars(select(Source).where(
        Source.enabled, Source.kind.in_(adapters.ENDPOINTS),
        ~select(Run.id).where(Run.source_id == Source.id, recent).exists()).with_for_update()).all()
    db.add_all(Run(source_id=s.id) for s in sources)
    return len(sources)


def rescore(db: Session, where=None) -> int:
    """Re-analyse open postings, after the profile, CV or date has changed."""
    profile = db.scalar(select(Profile))
    if not profile:
        return 0
    claims = confirmed_claims(db, profile)
    query = select(Opportunity).where(Opportunity.status != "closed")
    if where is not None:
        query = query.where(where)
    opportunities = db.scalars(query).all()
    for opp in opportunities:
        analyse(db, opp, profile, claims)
    return len(opportunities)

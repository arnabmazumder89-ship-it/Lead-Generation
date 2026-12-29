"""All tables. Importing this module registers them on Base.metadata."""
import uuid

from sqlalchemy import (
    Boolean, CheckConstraint, Column, DateTime, ForeignKey, Index, Integer, Numeric,
    String, Text, UniqueConstraint, Uuid, false,
)
from sqlalchemy.orm import relationship

from .core.time_utils import utcnow
from .database.base import Base
from .database.types import JSONType


def pk():
    return Column(Uuid, primary_key=True, default=uuid.uuid4)


def fk(target, nullable=False, ondelete="CASCADE", **kw):
    return Column(Uuid, ForeignKey(target, ondelete=ondelete), nullable=nullable, index=True, **kw)


def ts(nullable=True, default=None):
    return Column(DateTime(timezone=True), nullable=nullable, default=default)


class User(Base):
    __tablename__ = "users"
    id = pk()
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = ts(False, utcnow)


class Profile(Base):
    __tablename__ = "candidate_profiles"
    __table_args__ = (CheckConstraint("max_hours_per_week BETWEEN 1 AND 168"),)
    id = pk()
    user_id = fk("users.id", unique=True)
    display_name = Column(String, nullable=False, default="")
    max_hours_per_week = Column(Integer, nullable=False, default=10)
    full_time_allowed = Column(Boolean, nullable=False, default=False)
    # The owner's own statement that outside work is approved. Never inferred.
    outside_work_approved = Column(Boolean, nullable=False, default=False)


class CvVersion(Base):
    __tablename__ = "cv_versions"
    __table_args__ = (UniqueConstraint("profile_id", "checksum"),)
    id = pk()
    profile_id = fk("candidate_profiles.id")
    checksum = Column(String(64), nullable=False)
    parsed_text = Column(Text, nullable=False)
    created_at = ts(False, utcnow)
    claims = relationship("Claim", cascade="all, delete-orphan", order_by="Claim.skill")


class Claim(Base):
    __tablename__ = "candidate_claims"
    __table_args__ = (UniqueConstraint("cv_version_id", "skill"),)
    id = pk()
    cv_version_id = fk("cv_versions.id")
    skill = Column(String, nullable=False)
    source_span = Column(Text, nullable=False)
    status = Column(String, nullable=False, default="pending")  # pending|confirmed|rejected


class Company(Base):
    __tablename__ = "companies"
    id = pk()
    name = Column(String, nullable=False)
    canonical_domain = Column(String, unique=True, nullable=True)
    do_not_contact = Column(Boolean, nullable=False, default=False)
    is_demo = Column(Boolean, nullable=False, default=False)
    first_seen_at = ts(False, utcnow)


class Source(Base):
    """One approved place jobs come from: a job board, or the owner by hand."""
    __tablename__ = "sources"
    __table_args__ = (UniqueConstraint("kind", "board"),)
    id = pk()
    company_id = fk("companies.id")
    kind = Column(String, nullable=False)  # greenhouse|lever|lever_eu|ashby|manual|demo
    board = Column(String, nullable=False)
    enabled = Column(Boolean, nullable=False, default=False)
    reviewed_at = ts()  # when the owner last confirmed the source's terms
    disabled_reason = Column(String)
    created_at = ts(False, utcnow)
    company = relationship("Company")


class Document(Base):
    """The exact text a claim was read from. Never edited, only superseded."""
    __tablename__ = "source_documents"
    __table_args__ = (UniqueConstraint("source_id", "canonical_url", "content_hash"),)
    id = pk()
    source_id = fk("sources.id")
    canonical_url = Column(String, nullable=False)
    content_hash = Column(String(64), nullable=False)
    text = Column(Text, nullable=False)
    trust_level = Column(String, nullable=False)  # first_party|owner_supplied|demo
    parser_version = Column(String, nullable=False)
    fetched_at = ts(False, utcnow)


class Opportunity(Base):
    __tablename__ = "opportunities"
    __table_args__ = (
        UniqueConstraint("source_id", "external_id"),
        Index("idx_opp_filter", "status", "geographic_status", "engagement_status"),
    )
    id = pk()
    company_id = fk("companies.id")
    source_id = fk("sources.id")
    document_id = fk("source_documents.id")  # current version of the posting
    external_id = Column(String, nullable=False)
    canonical_url = Column(String, nullable=False)
    title = Column(String, nullable=False)
    location_raw = Column(String, nullable=False, default="")
    workplace = Column(String, nullable=False, default="")
    employment_type = Column(String, nullable=False, default="")
    description = Column(Text, nullable=False)
    pay_min = Column(Numeric(12, 2))
    pay_max = Column(Numeric(12, 2))
    pay_currency = Column(String(3))
    pay_unit = Column(String)
    geographic_status = Column(String, nullable=False, default="unknown")
    engagement_status = Column(String, nullable=False, default="unknown")
    status = Column(String, nullable=False, default="open")  # open|closed|dismissed
    # The owner offers contract help to a company whose post asks for something else, usually full-time.
    is_pitch = Column(Boolean, nullable=False, default=False, server_default=false())
    missed_runs = Column(Integer, nullable=False, default=0)
    published_at = ts()
    first_seen_at = ts(False, utcnow)
    last_verified_at = ts(False, utcnow)
    company = relationship("Company")
    source = relationship("Source")
    document = relationship("Document")
    match = relationship("Match", uselist=False, passive_deletes=True)


class Evidence(Base):
    __tablename__ = "evidence"
    __table_args__ = (UniqueConstraint("document_id", "purpose", "start_offset", "end_offset"),)
    id = pk()
    document_id = fk("source_documents.id")
    purpose = Column(String, nullable=False)  # geography|engagement|skill
    note = Column(String, nullable=False)
    excerpt = Column(Text, nullable=False)
    start_offset = Column(Integer, nullable=False)
    end_offset = Column(Integer, nullable=False)
    observed_at = ts(False, utcnow)


class Match(Base):
    __tablename__ = "matches"
    id = pk()
    opportunity_id = fk("opportunities.id", unique=True)
    cv_version_id = fk("cv_versions.id", nullable=True, ondelete="SET NULL")
    score = Column(Integer, nullable=False, index=True)
    components = Column(JSONType, nullable=False)
    requirements = Column(JSONType, nullable=False)
    missing = Column(JSONType, nullable=False)
    scoring_version = Column(String, nullable=False)
    computed_at = ts(False, utcnow)


class Clearance(Base):
    """A manual, dated, revocable decision. Only the owner creates these."""
    __tablename__ = "clearance_reviews"
    id = pk()
    company_id = fk("companies.id")
    opportunity_id = fk("opportunities.id", nullable=True)  # null = whole company
    state = Column(String, nullable=False)  # pending|cleared|blocked
    note = Column(Text, nullable=False, default="")
    owner_attestation = Column(Boolean, nullable=False, default=False)
    reviewed_at = ts(False, utcnow)
    expires_at = ts()
    revoked_at = ts()


class Draft(Base):
    __tablename__ = "outreach_drafts"
    id = pk()
    opportunity_id = fk("opportunities.id", unique=True)
    created_at = ts(False, utcnow)
    opportunity = relationship("Opportunity")
    revisions = relationship("DraftRevision", order_by="DraftRevision.revision_no", passive_deletes=True)


class DraftRevision(Base):
    """Immutable. Editing a draft adds a revision."""
    __tablename__ = "draft_revisions"
    __table_args__ = (UniqueConstraint("draft_id", "revision_no"),)
    id = pk()
    draft_id = fk("outreach_drafts.id")
    revision_no = Column(Integer, nullable=False)
    subject = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    claim_refs = Column(JSONType, nullable=False, default=list)
    author = Column(String, nullable=False)  # template | owner | model tag
    prompt_version = Column(String)
    content_hash = Column(String(64), nullable=False)
    created_at = ts(False, utcnow)


class Prospect(Base):
    """A lead from a search or a CSV. Unverified: it is only a link until the owner adds it."""
    __tablename__ = "prospects"
    id = pk()
    dedupe_key = Column(String, unique=True, nullable=False)  # kind:board, or the URL
    url = Column(String, nullable=False)
    title = Column(String, nullable=False)
    company_name = Column(String, nullable=False, default="")
    snippet = Column(Text, nullable=False, default="")
    origin = Column(String, nullable=False)  # the search query, or "CSV import"
    kind = Column(String)  # set when the link is a job board we can read
    board = Column(String)
    status = Column(String, nullable=False, default="new", index=True)  # new|added|dismissed
    posted_at = ts()  # when the post was written, if known
    created_at = ts(False, utcnow)


class SavedSearch(Base):
    """A Hacker News search the worker repeats every day."""
    __tablename__ = "saved_searches"
    id = pk()
    query = Column(String, unique=True, nullable=False)
    next_run_at = ts(False, utcnow)
    last_run_at = ts()  # empty while waiting for its first or a requested run
    added = Column(Integer, nullable=False, default=0)  # new links in the last run
    error = Column(String)
    created_at = ts(False, utcnow)


class Run(Base):
    """One fetch of one source. The table doubles as the durable job queue."""
    __tablename__ = "runs"
    __table_args__ = (Index("idx_runs_queue", "status", "next_attempt_at"),)
    id = pk()
    source_id = fk("sources.id")
    status = Column(String, nullable=False, default="queued")  # queued|leased|retry_wait|succeeded|failed|cancelled
    attempts = Column(Integer, nullable=False, default=0)
    next_attempt_at = ts(False, utcnow)
    lease_until = ts()
    counts = Column(JSONType)
    error_code = Column(String)
    error_message = Column(String)
    created_at = ts(False, utcnow)
    ended_at = ts()
    source = relationship("Source")


class AuditEvent(Base):
    """Append-only. No foreign keys, so history survives deletions."""
    __tablename__ = "audit_events"
    id = pk()
    action = Column(String, nullable=False)
    object_type = Column(String, nullable=False)
    object_id = Column(String, nullable=False)
    details = Column(JSONType)
    occurred_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

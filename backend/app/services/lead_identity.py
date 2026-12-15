"""Stable identity and placeholder contact details for imported leads.

Shared by every import path — the web scraper and the platform integrations —
because they all face the same two problems: the `leads` table requires an
email, and a source that doesn't supply one still needs each record to be
distinguishable so deduplication works across repeat runs.
"""
import hashlib
from typing import Dict, Iterable, Optional

# Fields that identify *who* a record is about. Volatile columns — price,
# "posted 3 days ago", view counts, ratings — are deliberately excluded:
# hashing the whole record made the identity change whenever any of them
# moved, producing a fresh source_id and a duplicate lead on the next run.
IDENTITY_FIELDS = ("name", "email", "company", "title", "position", "location")


def content_hash(record: Dict[str, str], fields: Optional[Iterable[str]] = None) -> str:
    """Stable fingerprint of the identifying parts of a record."""
    candidates = list(fields or IDENTITY_FIELDS)
    keys = [k for k in candidates if str(record.get(k) or "").strip()]
    if not keys:
        keys = sorted(record)
    return hashlib.sha1(
        "|".join(f"{k}={record.get(k, '')}" for k in keys).encode("utf-8")
    ).hexdigest()[:16]


# RFC 2606 reserves example.com; mail to it goes nowhere. Using it means a
# synthetic address can never be delivered to an uninvolved third party.
SYNTHETIC_DOMAIN = "no-contact.example.com"


def synthetic_email(source: str, identity: str) -> str:
    """A clearly-fake, unique, non-deliverable address.

    For sources that publish no contact address. Two failure modes this
    replaces:

    1. A single shared constant per platform (`contact@upwork.client`,
       `jobs@remoteok.contact`). Identical for every record, so deduplication
       on email meant only the first lead from a search ever imported and the
       rest were silently discarded as duplicates.
    2. An address guessed from the company name (`jobs@{company}.com`). When
       the guess was malformed it failed validation and the lead was dropped;
       when it happened to look right it was worse — a deliverable address at
       a real company that nobody consented to being contacted at.

    The result sorts and dedupes correctly, says plainly that it is not real,
    and cannot receive mail.
    """
    digest = hashlib.sha1(f"{source}:{identity}".encode("utf-8")).hexdigest()[:12]
    clean = "".join(ch for ch in source.lower() if ch.isalnum()) or "lead"
    return f"{clean}+{digest}@{SYNTHETIC_DOMAIN}"


def is_synthetic_email(email: str) -> bool:
    """True if this address was generated rather than scraped."""
    return email.strip().lower().endswith("@" + SYNTHETIC_DOMAIN)


def placeholder_email(identity: str, source_url: str = "") -> str:
    """Synthetic address for a record whose source supplies no email.

    Unique per record and traceable back to the source. A single shared
    placeholder collided on the email index, so deduplication discarded every
    row after the first.

    Always on a reserved example.com domain: putting the scraped site's own
    domain here produced a deliverable address at a real company (catch-all
    mailboxes accept anything) that nobody consented to being contacted at.
    `source_url` is kept for callers; the source lives in extra_data.
    """
    digest = hashlib.sha1(identity.encode("utf-8")).hexdigest()[:10]
    return f"scraped+{digest}@scraped.example.com"

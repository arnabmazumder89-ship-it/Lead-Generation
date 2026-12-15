"""Transparent lead scoring for local service businesses.

The product's promise (see Lead_Goal.md, pillar 5) is that a user can see *why*
a lead scored the way it did, in plain language — not just a black-box number.
So scoring is deterministic and rubric-based here: every point is attributed to
a named signal with a human-readable reason, and the same inputs always produce
the same explanation. No AI call is required, which also means the score still
works when the local model is offline.

Three axes, matching the plan's "fit / intent / reachability" rubric:

* reachability (0-40) — can outreach actually land? For a cold local-business
  lead this is the make-or-break signal, so it carries the most weight.
* fit (0-30) — is this the kind of target we mean: a real, identifiable local
  business with a location and a category?
* intent (0-30) — is it an active, established business worth the effort?
  Reviews and where the lead came from stand in for expressed intent, which a
  scraped lead does not have.

The overall score is the sum (0-100). Tier thresholds (A >= 80, B >= 60) are
owned by the frontend; this module only produces the number and the reasons.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .lead_identity import SYNTHETIC_DOMAIN

# Per-source intent weight, 0.0-1.0, scaled into the intent axis. Mirrors the
# ordering in LeadService.SOURCE_SCORES but expressed as intent specifically:
# how much the origin of the lead implies they are in-market. A stated request
# (an audit) is high; a name scraped off a map is low but real.
_SOURCE_INTENT: Dict[str, float] = {
    "automation_audit": 1.0,
    "crm_audit": 1.0,
    "sales_followups_landing": 1.0,
    "crm_cleanup_landing": 1.0,
    "demo_booking": 1.0,
    "referral": 0.9,
    "apollo": 0.7,
    "linkedin": 0.7,
    "upwork": 0.7,
    "ai_search": 0.6,
    "social_media": 0.5,
    "email_campaign": 0.5,
    "google_maps": 0.4,
    "google_places": 0.4,
    "web_scraper": 0.35,
    "website": 0.3,
}
_DEFAULT_SOURCE_INTENT = 0.3

# Axis ceilings. Kept as named constants so the reasons can show "x / max".
REACHABILITY_MAX = 40
FIT_MAX = 30
INTENT_MAX = 30


@dataclass
class Reason:
    """One attributed line of the explanation."""

    axis: str          # "reachability" | "fit" | "intent"
    label: str         # human sentence, e.g. "Has a direct phone number"
    points: int
    good: bool         # True = a signal earned points; False = a gap

    def as_dict(self) -> Dict[str, Any]:
        return {"axis": self.axis, "label": self.label, "points": self.points, "good": self.good}


@dataclass
class ScoreBreakdown:
    """The full, serialisable result of scoring one lead."""

    overall: int
    reachability: int
    fit: int
    intent: int
    summary: str
    reasons: List[Reason] = field(default_factory=list)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "overall": self.overall,
            "reachability": self.reachability,
            "fit": self.fit,
            "intent": self.intent,
            "summary": self.summary,
            "reasons": [r.as_dict() for r in self.reasons],
        }


# ------------------------------------------------------------------ helpers

def _digits(value: Any) -> int:
    return sum(ch.isdigit() for ch in str(value or ""))


def _is_reachable_email(email: Any) -> bool:
    """True only for an address outreach could actually reach.

    The import paths substitute generated addresses when a source publishes no
    email: `synthetic_email` on the reserved no-contact domain, and
    `placeholder_email` with a `scraped+` local part. Neither can receive mail,
    so neither should earn reachability points.
    """
    text = str(email or "").strip().lower()
    if not text or "@" not in text:
        return False
    local, _, domain = text.partition("@")
    if domain.endswith("example.com") or domain == SYNTHETIC_DOMAIN:
        return False
    if local.startswith("scraped+"):
        return False
    return True


def _float(value: Any) -> Optional[float]:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------- scoring

def score_lead(lead: Dict[str, Any]) -> ScoreBreakdown:
    """Score one lead and explain every point.

    Accepts a plain dict (a `LeadCreate`-shaped payload or a serialised ORM
    row). Reads `extra_data` for the richer signals a maps/scrape source
    provides — address, website, rating, review count, category/types.
    """
    extra = lead.get("extra_data") or {}
    reasons: List[Reason] = []

    # ---- reachability (0-40) -------------------------------------------
    reach = 0
    if _digits(lead.get("phone")) >= 10:
        reach += 18
        reasons.append(Reason("reachability", "Has a direct phone number", 18, True))
    else:
        reasons.append(Reason("reachability", "No usable phone number", 0, False))

    website = lead.get("website") or extra.get("website")
    if str(website or "").strip():
        reach += 12
        reasons.append(Reason("reachability", "Has a website", 12, True))
    else:
        reasons.append(Reason("reachability", "No website found", 0, False))

    if _is_reachable_email(lead.get("email")):
        reach += 10
        reasons.append(Reason("reachability", "Has a real email address", 10, True))
    else:
        reasons.append(Reason("reachability", "No real email — outreach needs phone or a form", 0, False))
    reach = min(reach, REACHABILITY_MAX)

    # ---- fit (0-30) -----------------------------------------------------
    fit = 0
    if str(lead.get("name") or "").strip():
        fit += 6
        reasons.append(Reason("fit", "Business is named", 6, True))
    else:
        reasons.append(Reason("fit", "No business name", 0, False))

    address = extra.get("address") or lead.get("location")
    if str(address or "").strip():
        fit += 12
        reasons.append(Reason("fit", "Has a physical location", 12, True))
    else:
        reasons.append(Reason("fit", "No location on record", 0, False))

    category = extra.get("category") or extra.get("types")
    if category:
        fit += 6
        reasons.append(Reason("fit", "Business category is known", 6, True))
    else:
        reasons.append(Reason("fit", "Business category unknown", 0, False))

    size = lead.get("company_size")
    if isinstance(size, int) and size > 0:
        # Local SMB sweet spot: a handful to a couple hundred people. Anything
        # in range is a full fit signal; larger still counts but less — it may
        # be past the segment this tool targets.
        fit += 6 if size <= 200 else 3
        reasons.append(Reason("fit", f"Company size known ({size})", 6 if size <= 200 else 3, True))
    else:
        reasons.append(Reason("fit", "Company size unknown", 0, False))
    fit = min(fit, FIT_MAX)

    # ---- intent (0-30) --------------------------------------------------
    intent = 0
    source = str(lead.get("source") or "").lower()
    weight = _SOURCE_INTENT.get(source, _DEFAULT_SOURCE_INTENT)
    source_pts = round(weight * 15)
    intent += source_pts
    reasons.append(
        Reason("intent", f"Lead source: {source or 'unknown'}", source_pts, source_pts >= 8)
    )

    reviews = _float(extra.get("total_ratings") or extra.get("review_count"))
    rating = _float(extra.get("rating"))
    if reviews and reviews > 0:
        intent += 8
        reasons.append(
            Reason("intent", f"Established — {int(reviews)} reviews", 8, True)
        )
        if rating and rating >= 4.0:
            intent += 7
            reasons.append(Reason("intent", f"Well rated ({rating:.1f}★)", 7, True))
    else:
        reasons.append(Reason("intent", "No review history to confirm it's active", 0, False))
    intent = min(intent, INTENT_MAX)

    overall = min(100, reach + fit + intent)
    summary = _summarise(overall, reach, fit, intent, reasons)

    return ScoreBreakdown(
        overall=overall,
        reachability=reach,
        fit=fit,
        intent=intent,
        summary=summary,
        reasons=reasons,
    )


def _summarise(overall: int, reach: int, fit: int, intent: int, reasons: List[Reason]) -> str:
    """One plain-language sentence a salesperson can act on."""
    if overall >= 80:
        head = "Strong lead"
    elif overall >= 60:
        head = "Solid lead"
    elif overall >= 40:
        head = "Worth a look"
    else:
        head = "Low-priority lead"

    # Lead with the biggest gap, since that's what the user would fix or weigh.
    if reach <= REACHABILITY_MAX // 2:
        tail = "hard to reach — no direct contact channel"
    elif intent <= INTENT_MAX // 3:
        tail = "little signal it's active or in-market"
    elif fit <= FIT_MAX // 2:
        tail = "thin business detail on file"
    else:
        wins = [r.label.lower() for r in reasons if r.good][:2]
        tail = " and ".join(wins) if wins else "solid across the board"

    return f"{head} — {tail}."


def overall_score(lead: Dict[str, Any]) -> int:
    """Convenience: just the 0-100 number."""
    return score_lead(lead).overall

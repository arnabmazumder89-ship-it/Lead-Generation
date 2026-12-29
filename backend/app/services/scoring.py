"""The fit score: a fixed weighted sum, computed here and never by a model."""
import re
from datetime import datetime

VERSION = "fit-2"
WEIGHTS = {
    "skill_match": 0.35, "geographic_fit": 0.20, "engagement_fit": 0.20,
    "seniority_fit": 0.10, "signal_strength": 0.10, "freshness": 0.05,
}
assert abs(sum(WEIGHTS.values()) - 1) < 1e-9

GEOGRAPHY = {"confirmed_india": 1.0, "confirmed_worldwide": 1.0, "conditional": 0.5}
SIGNAL = {"first_party": 1.0, "demo": 1.0, "aggregator": 0.7, "owner_supplied": 0.4}

_ALIGNED = re.compile(r"\b(?:senior|sr\.?|staff|lead|principal|architect)(?!\w)", re.I)
_ADJACENT = re.compile(r"\b(?:mid(?:[- ]level)?|intermediate|founding|manager)\b", re.I)


def fit(components: dict[str, float]) -> int:
    total = sum(WEIGHTS[k] * components[k] for k in WEIGHTS)
    return int(round(total * 100, 6) + 0.5)  # half-up


def skill_match(requirements: dict[str, dict], confirmed: set[str]) -> float:
    """Share of the named skills the owner has, reduced when fewer than three match:
    a posting that names one skill says little about the work."""
    weight = {s: 2 if r["must_have"] else 1 for s, r in requirements.items()}
    total = sum(weight.values())
    share = sum(w for s, w in weight.items() if s in confirmed) / total if total else 0.0
    return share * min(1, len(weight.keys() & confirmed) / 3)


# ponytail: assumes a senior/lead candidate, as the spec does; make it a profile field if that changes.
def seniority_fit(title: str) -> float:
    return 1.0 if _ALIGNED.search(title) else 0.5 if _ADJACENT.search(title) else 0.0


def freshness(verified_at: datetime, now: datetime) -> float:
    days = (now - verified_at).days
    return 1.0 if days <= 7 else 0.5 if days <= 30 else 0.2 if days <= 90 else 0.0

"""Checks for the transparent scoring rubric (app/services/lead_scoring.py).

Plain runnable script, matching validate_scrapers.py — the repo has no pytest
setup. Run:

    python test_lead_scoring.py

Exits non-zero on the first failed assertion. The invariant test
(reasons-sum-equals-axis) is the one that matters most: it guarantees the UI
breakdown can always be made to reconcile with the axis bars.
"""
import sys

from app.services.lead_scoring import (
    FIT_MAX,
    INTENT_MAX,
    REACHABILITY_MAX,
    score_lead,
)

# A strong local-business lead as Google Places delivers it: real phone and
# website, an address, a category, plenty of reviews — but only a generated
# placeholder email, which must NOT count as reachable.
PLACES_LEAD = {
    "name": "Bright Spark Electric",
    "email": "scraped+abc123@brightspark.com",  # placeholder_email format
    "phone": "(503) 555-0192",
    "source": "google_maps",
    "company_size": None,
    "extra_data": {
        "address": "123 SE Main St, Portland, OR",
        "website": "https://brightspark.com",
        "rating": 4.7,
        "total_ratings": 214,
        "types": ["electrician", "point_of_interest"],
    },
}

# Nothing to work with: no phone/site, a non-deliverable synthetic address.
THIN_LEAD = {
    "name": "Some Freelancer",
    "email": "web+9f@no-contact.example.com",  # synthetic_email format
    "phone": "",
    "source": "web_scraper",
    "company_size": None,
    "extra_data": {},
}


def _axis_reasons(breakdown, axis):
    return [r for r in breakdown.reasons if r.axis == axis]


def check_reconciles(lead, label):
    """Each axis sub-score must equal the sum of its reasons' points.

    This is the invariant the UI relies on to show a breakdown that adds up. It
    catches the class of bug where a reason contributes points but is flagged
    'not good' and then rendered as 0.
    """
    b = score_lead(lead)
    for axis, sub in (
        ("reachability", b.reachability),
        ("fit", b.fit),
        ("intent", b.intent),
    ):
        total = sum(r.points for r in _axis_reasons(b, axis))
        assert total == sub, (
            f"[{label}] {axis}: reasons sum to {total} but sub-score is {sub} "
            f"(a reason contributes points the breakdown won't display)"
        )
    assert b.overall == min(100, b.reachability + b.fit + b.intent), (
        f"[{label}] overall {b.overall} != capped sum of axes"
    )


def check_placeholder_email_not_reachable():
    b = score_lead(PLACES_LEAD)
    email_reasons = [r for r in b.reasons if "email" in r.label.lower()]
    assert email_reasons, "expected an email reason"
    assert all(r.points == 0 and not r.good for r in email_reasons), (
        "a placeholder/scraped email must not earn reachability points"
    )
    # Phone (18) + website (12) but no email (0) => 30 of 40.
    assert b.reachability == 30, f"expected reachability 30, got {b.reachability}"
    # Solid but not perfect: real contactability with a review history.
    assert 60 <= b.overall <= 80, f"expected Places lead in 60-80, got {b.overall}"


def check_synthetic_email_not_reachable():
    b = score_lead(THIN_LEAD)
    assert b.reachability == 0, f"thin lead should be unreachable, got {b.reachability}"
    assert b.overall < 30, f"thin lead should score low, got {b.overall}"


def check_axis_caps_never_exceeded():
    for lead, label in ((PLACES_LEAD, "places"), (THIN_LEAD, "thin")):
        b = score_lead(lead)
        assert 0 <= b.reachability <= REACHABILITY_MAX, label
        assert 0 <= b.fit <= FIT_MAX, label
        assert 0 <= b.intent <= INTENT_MAX, label
        assert 0 <= b.overall <= 100, label


def check_deterministic():
    a = score_lead(PLACES_LEAD).as_dict()
    b = score_lead(PLACES_LEAD).as_dict()
    assert a == b, "scoring must be deterministic for identical input"


def check_missing_extra_data_safe():
    # No extra_data key at all — must not raise.
    b = score_lead({"name": "X", "email": "", "phone": "", "source": "manual"})
    assert b.overall >= 0


CHECKS = [
    ("reconciles (places)", lambda: check_reconciles(PLACES_LEAD, "places")),
    ("reconciles (thin)", lambda: check_reconciles(THIN_LEAD, "thin")),
    ("placeholder email not reachable", check_placeholder_email_not_reachable),
    ("synthetic email not reachable", check_synthetic_email_not_reachable),
    ("axis caps", check_axis_caps_never_exceeded),
    ("deterministic", check_deterministic),
    ("missing extra_data safe", check_missing_extra_data_safe),
]


def main() -> int:
    failed = 0
    for name, fn in CHECKS:
        try:
            fn()
            print(f"  PASS  {name}")
        except AssertionError as exc:
            failed += 1
            print(f"  FAIL  {name}: {exc}")
    print(f"\n{len(CHECKS) - failed}/{len(CHECKS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

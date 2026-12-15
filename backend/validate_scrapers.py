"""
Validation harness for the lead scraping / data collection module.

Runs the scraper against free, legally-scrapable sources and reports the
numbers needed to judge it: records attempted, records parsed, per-field
accuracy, and every error encountered.

    python validate_scrapers.py              # all suites
    python validate_scrapers.py --suite books
    python validate_scrapers.py --list

Targets are deliberately limited to sources that permit automated access:
sites built for scraper testing, and open government data. Nothing here
touches a site whose terms forbid it.
"""
import argparse
import csv
import io
import sys
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

import requests

from app.services.scraper_runner import assign_identities
from app.services.web_scraper_service import WebScraperService


@dataclass
class FieldSpec:
    """What a field should look like when extraction worked."""

    name: str
    required: bool = True
    validator: Optional[Callable[[str], bool]] = None

    def accepts(self, value: str) -> bool:
        if not value:
            return not self.required
        return self.validator(value) if self.validator else True


@dataclass
class Suite:
    key: str
    label: str
    source_type: str
    url: str
    selectors: Dict[str, str]
    fields: List[FieldSpec]
    pagination_selector: Optional[str] = None
    max_pages: int = 1
    expected_per_page: Optional[int] = None
    notes: str = ""
    # Hand-verified records, matched by name. Presence checks alone cannot
    # tell a right value from a wrong one — these assert exact equality, and
    # are what actually protects the encoding and truncation fixes.
    ground_truth: Dict[str, Dict[str, str]] = field(default_factory=dict)
    # The field that genuinely distinguishes one record from another. On
    # quotes.toscrape.com `name` is the author, and 30 quotes legitimately
    # share 20 authors — the quote text is what must be unique.
    distinct_by: Optional[str] = None


@dataclass
class SuiteResult:
    suite: Suite
    attempted: int = 0
    parsed: int = 0
    pages: int = 0
    field_hits: Dict[str, int] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    duplicates: int = 0
    elapsed: float = 0.0
    truth_checked: int = 0
    truth_passed: int = 0
    truth_failures: List[str] = field(default_factory=list)
    field_present: Dict[str, int] = field(default_factory=dict)

    required_fields: List[str] = field(default_factory=list)

    @property
    def accuracy(self) -> float:
        """Share of (record, required-field) pairs that produced a good value.

        Optional fields are excluded: an absent optional field is a correct
        result, and counting it as a hit would inflate the score.
        """
        required = [f for f in self.field_hits if f in self.required_fields]
        if not self.parsed or not required:
            return 0.0
        total = self.parsed * len(required)
        return 100.0 * sum(self.field_hits[f] for f in required) / total


# --------------------------------------------------------------------- suites

def _looks_like_price(v: str) -> bool:
    return any(ch.isdigit() for ch in v) and any(
        sym in v for sym in ("£", "$", "€", "¥")
    )


def _looks_like_phone(v: str) -> bool:
    # "N/A" is a placeholder the integration substitutes when a business lists
    # no number. It is non-empty, so a bare presence check scored it as a hit.
    return sum(ch.isdigit() for ch in v) >= 10


def _non_trivial(v: str) -> bool:
    # Guards against a selector that grabs a truncated or placeholder value.
    return len(v.strip()) > 2 and not v.strip().endswith("...")


SUITES: List[Suite] = [
    Suite(
        key="books",
        label="books.toscrape.com",
        source_type="structured test site",
        url="https://books.toscrape.com/catalogue/page-1.html",
        selectors={
            "_container": "article.product_pod",
            # @title, because the anchor's text is truncated with an ellipsis.
            "name": "h3 a @title",
            "price": "p.price_color",
            "availability": "p.instock.availability",
            "link": "h3 a[href]",
        },
        fields=[
            FieldSpec("name", validator=_non_trivial),
            FieldSpec("price", validator=_looks_like_price),
            FieldSpec("availability"),
            FieldSpec("link"),
        ],
        pagination_selector="li.next a",
        max_pages=3,
        expected_per_page=20,
        notes="Built for scraper testing. Clean, consistent markup.",
        distinct_by="name",
        ground_truth={
            # Exact values, hand-verified. The price assertions are what catch
            # a mis-decoded £ (Â£51.77), which a presence check cannot see.
            "A Light in the Attic": {"price": "£51.77", "availability": "In stock"},
            "Tipping the Velvet": {"price": "£53.74"},
            "Soumission": {"price": "£50.10"},
            "Sharp Objects": {"price": "£47.82"},
            "Sapiens: A Brief History of Humankind": {"price": "£54.23"},
        },
    ),
    Suite(
        key="quotes",
        label="quotes.toscrape.com",
        source_type="structured test site (different DOM)",
        url="https://quotes.toscrape.com/page/1/",
        selectors={
            "_container": "div.quote",
            "name": "small.author",
            "company": "span.text",
            "link": "a[href]",
            # Deliberately absent on the page: proves a missing field is
            # reported as empty rather than silently dropping the record.
            "phone": "span.telephone-number-that-does-not-exist",
        },
        fields=[
            FieldSpec("name", validator=_non_trivial),
            FieldSpec("company", validator=_non_trivial),
            FieldSpec("link"),
            FieldSpec("phone", required=False),
        ],
        pagination_selector="li.next a",
        max_pages=3,
        expected_per_page=10,
        notes="Second DOM shape; includes an intentionally missing field.",
        distinct_by="company",  # the quote text; the author repeats by design
    ),
]

# Bulk CSV ingestion — no scraping, exercises the downstream parse path.
# A small, stable, openly-licensed dataset.
CSV_SOURCE = (
    "https://raw.githubusercontent.com/datasets/country-list/main/data.csv"
)


# ------------------------------------------------------------------ execution

def run_suite(suite: Suite) -> SuiteResult:
    service = WebScraperService()
    result = SuiteResult(suite=suite)
    started = time.time()

    outcome = service.scrape(
        url=suite.url,
        selectors=suite.selectors,
        pagination_enabled=bool(suite.pagination_selector),
        pagination_selector=suite.pagination_selector,
        max_pages=suite.max_pages,
    )

    result.elapsed = time.time() - started
    result.pages = outcome.pages_scraped
    result.parsed = len(outcome.records)
    # Against pages_requested, not pages_scraped: sizing it to what actually
    # came back meant a truncated run still scored 100% with 0 errors.
    result.attempted = (
        (suite.expected_per_page or 0) * outcome.pages_requested
        if suite.expected_per_page
        else len(outcome.records)
    )
    result.errors = [f"{e.kind}: {e.message}" for e in outcome.errors]

    result.required_fields = [f.name for f in suite.fields if f.required]
    for spec in suite.fields:
        result.field_hits[spec.name] = sum(
            1 for record in outcome.records if spec.accepts(record.get(spec.name, ""))
        )
        result.field_present[spec.name] = sum(
            1 for record in outcome.records if (record.get(spec.name) or "").strip()
        )

    # Measured with the same identity function the importer uses, so this
    # number reflects what dedup would actually do.
    identities = assign_identities(outcome.records, suite.url)
    result.duplicates = len(identities) - len(set(identities))

    # Independent invariant: distinct records must stay distinct. Measuring
    # duplicates only with assign_identities would be testing a function with
    # itself.
    if suite.distinct_by:
        values = [r.get(suite.distinct_by, "") for r in outcome.records]
        if len(set(values)) != len(values):
            result.errors.append(
                f"{suite.distinct_by} collision: {len(values)} records, "
                f"{len(set(values))} distinct — records are being merged"
            )

    by_name = {r.get("name", ""): r for r in outcome.records}
    for name, expected in suite.ground_truth.items():
        result.truth_checked += 1
        actual = by_name.get(name)
        if actual is None:
            result.truth_failures.append(f"{name!r}: not found in results")
            continue
        bad = {k: (v, actual.get(k)) for k, v in expected.items() if actual.get(k) != v}
        if bad:
            result.truth_failures.append(f"{name!r}: {bad}")
        else:
            result.truth_passed += 1

    return result


def run_places_suite() -> Optional[SuiteResult]:
    """Maps-based source: Google Places, via the real integration.

    Skipped when GOOGLE_API_KEY is unset. Live business data has no fixed
    ground truth, so correctness is asserted structurally instead: every
    record must carry a plausible phone number and an address containing the
    city that was searched for.

    Costs API quota — one Text Search plus one Place Details per record.
    """
    from app.integrations.platform_integrations import GoogleMapsIntegration

    integration = GoogleMapsIntegration()
    if not integration.enabled:
        return None

    city = "Portland, OR"
    suite = Suite(
        key="places",
        label="Google Places API",
        source_type="maps-based (live business data)",
        url="places:textsearch",
        selectors={},
        fields=[
            FieldSpec("name"),
            FieldSpec("phone", validator=_looks_like_phone),
            FieldSpec("address"),
            FieldSpec("website", required=False),
            # Google Places never returns an email; the importer substitutes a
            # placeholder. Marked optional so its absence is not a failure.
            FieldSpec("email", required=False),
        ],
        expected_per_page=20,
        notes="Live data. Structural assertions instead of fixed ground truth.",
        distinct_by="source_id",
    )
    result = SuiteResult(suite=suite)
    started = time.time()

    try:
        leads = integration.search_places("electrician", location=city, limit=20)
    except Exception as exc:
        result.errors.append(f"{exc.__class__.__name__}: {exc}")
        result.elapsed = time.time() - started
        return result

    # Flatten extra_data up so the shared field-coverage code can see it.
    records = [
        {
            "name": l.get("name", ""),
            "phone": l.get("phone", ""),
            "email": l.get("email", ""),
            "source_id": l.get("source_id", ""),
            "address": (l.get("extra_data") or {}).get("address", ""),
            "website": (l.get("extra_data") or {}).get("website", ""),
        }
        for l in leads
    ]

    result.elapsed = time.time() - started
    result.pages = 1
    result.parsed = len(records)
    result.attempted = suite.expected_per_page or len(records)
    result.required_fields = [f.name for f in suite.fields if f.required]
    for spec in suite.fields:
        result.field_hits[spec.name] = sum(
            1 for r in records if spec.accepts(r.get(spec.name, ""))
        )
        result.field_present[spec.name] = sum(
            1 for r in records if (r.get(spec.name) or "").strip()
        )

    ids = [r["source_id"] for r in records]
    result.duplicates = len(ids) - len(set(ids))

    # Structural correctness, in place of fixed ground truth.
    city_token = city.split(",")[0].strip().lower()
    for r in records:
        result.truth_checked += 1
        problems = []
        # A business that lists no phone is a gap in the source, not a parsing
        # error — it shows up in coverage. Only validate what is present.
        phone = r["phone"].strip()
        if phone and phone.upper() != "N/A" and not _looks_like_phone(phone):
            problems.append(f"phone {phone!r} is malformed")
        addr = r["address"].lower()
        if city_token not in addr and ", or" not in addr:
            problems.append(f"address {r['address']!r} is not in {city}")
        if problems:
            result.truth_failures.append(f"{r['name']!r}: {'; '.join(problems)}")
        else:
            result.truth_passed += 1

    return result


def run_csv_suite() -> SuiteResult:
    """Volume/ingestion test: parse a bulk CSV the way an import would."""
    suite = Suite(
        key="csv",
        label="open dataset (bulk CSV)",
        source_type="bulk structured data",
        url=CSV_SOURCE,
        selectors={},
        fields=[FieldSpec("Name"), FieldSpec("Code")],
        notes="No scraping; exercises the ingestion/parse path at volume.",
    )
    result = SuiteResult(suite=suite)
    started = time.time()

    try:
        response = requests.get(CSV_SOURCE, timeout=30)
        response.raise_for_status()
        rows = list(csv.DictReader(io.StringIO(response.text)))
    except Exception as exc:
        result.errors.append(f"{exc.__class__.__name__}: {exc}")
        result.elapsed = time.time() - started
        return result

    result.elapsed = time.time() - started
    result.pages = 1
    result.attempted = len(rows)
    result.parsed = len(rows)
    result.required_fields = [f.name for f in suite.fields if f.required]
    for spec in suite.fields:
        result.field_hits[spec.name] = sum(
            1 for row in rows if (row.get(spec.name) or "").strip()
        )
        result.field_present[spec.name] = result.field_hits[spec.name]
    names = [r.get("Name") for r in rows]
    result.duplicates = len(names) - len(set(names))
    return result


def run_failure_probes() -> List[Dict[str, str]]:
    """Deliberately break things and confirm each failure is reported."""
    service = WebScraperService()
    selectors = {"_container": "article.product_pod", "name": "h3 a @title"}
    probes = [
        ("404 page", "https://books.toscrape.com/no-such-page"),
        ("unresolvable host", "https://no-such-host-xyz123.invalid/"),
        ("internal address (SSRF)", "http://169.254.169.254/latest/meta-data/"),
        ("loopback (SSRF)", "http://127.0.0.1:9/"),
    ]

    rows = []
    for label, url in probes:
        outcome = service.scrape(url, selectors)
        rows.append(
            {
                "probe": label,
                "surfaced": "yes" if outcome.errors else "NO  <-- silent failure",
                "kind": outcome.errors[0].kind if outcome.errors else "-",
                "message": outcome.errors[0].message if outcome.errors else "-",
            }
        )

    # A selector that matches nothing is not an error — it is zero records.
    outcome = service.scrape(
        "https://books.toscrape.com/", {"_container": "div.nothing-matches", "name": "h1"}
    )
    rows.append(
        {
            "probe": "selector matches nothing",
            "surfaced": "n/a — 0 records is not an error",
            "kind": "-" if not outcome.errors else outcome.errors[0].kind,
            "message": f"{len(outcome.records)} records, ok={outcome.ok}",
        }
    )
    return rows


# -------------------------------------------------------------------- reporting

def print_table(results: List[SuiteResult]) -> None:
    print()
    print("=" * 100)
    print("TRACKING TABLE")
    print("=" * 100)
    header = f"{'source':<34} {'type':<28} {'att':>5} {'parsed':>7} {'cov%':>7} {'dupes':>6} {'errors':>7}"
    print(header)
    print("-" * 100)
    for r in results:
        print(
            f"{r.suite.label:<34} {r.suite.source_type:<28} "
            f"{r.attempted:>5} {r.parsed:>7} {r.accuracy:>6.1f}% "
            f"{r.duplicates:>6} {len(r.errors):>7}"
        )
    print("-" * 100)

    for r in results:
        if not r.field_hits:
            continue
        print(f"\n  {r.suite.label} — per-field coverage ({r.parsed} records):")
        for name, hits in r.field_hits.items():
            pct = 100.0 * hits / r.parsed if r.parsed else 0.0
            if name not in r.required_fields:
                # `hits` counts "acceptable", and absent is acceptable for an
                # optional field — so printing it as a percentage reads as a
                # success when nothing was extracted at all.
                present = r.field_present.get(name, 0)
                pres_pct = 100.0 * present / r.parsed if r.parsed else 0.0
                print(
                    f"    {name:<16} {present:>4}/{r.parsed:<4} {pres_pct:>6.1f}%"
                    "   (optional — present, absence is valid)"
                )
                continue
            flag = "" if pct >= 90 else "   <-- below 90%"
            print(f"    {name:<16} {hits:>4}/{r.parsed:<4} {pct:>6.1f}%{flag}")
        if r.truth_checked:
            mark = "" if r.truth_passed == r.truth_checked else "   <-- MISMATCH"
            print(
                f"    {'ground truth':<16} {r.truth_passed:>4}/{r.truth_checked:<4} "
                f"verified{mark}"
            )
            for failure in r.truth_failures:
                print(f"      {failure}")
        if r.errors:
            for err in r.errors:
                print(f"    ERROR: {err}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", help="run one suite by key (books, quotes, csv)")
    parser.add_argument("--list", action="store_true", help="list suites and exit")
    args = parser.parse_args()

    if args.list:
        for s in SUITES:
            print(f"  {s.key:<8} {s.label:<32} {s.source_type}")
        print(f"  {'places':<8} {'Google Places API':<32} maps-based (needs GOOGLE_API_KEY)")
        print(f"  {'csv':<8} {'open dataset (bulk CSV)':<32} bulk structured data")
        return 0

    results: List[SuiteResult] = []
    for suite in SUITES:
        if args.suite and args.suite != suite.key:
            continue
        print(f"running {suite.key}: {suite.url}")
        results.append(run_suite(suite))

    if not args.suite or args.suite == "places":
        print("running places: Google Places API")
        places = run_places_suite()
        if places is None:
            print("  SKIPPED — GOOGLE_API_KEY is not set")
        else:
            results.append(places)

    if not args.suite or args.suite == "csv":
        print(f"running csv: {CSV_SOURCE}")
        results.append(run_csv_suite())

    print_table(results)

    print()
    print("=" * 100)
    print("FAILURE HANDLING  (does a broken request surface, or vanish?)")
    print("=" * 100)
    print(f"{'probe':<28} {'error surfaced?':<34} {'kind':<18} detail")
    print("-" * 100)
    for row in run_failure_probes():
        print(
            f"{row['probe']:<28} {row['surfaced']:<34} {row['kind']:<18} {row['message'][:36]}"
        )

    print()
    below = [r for r in results if r.parsed and r.accuracy < 90]
    failed = [r for r in results if r.errors]
    mismatched = [r for r in results if r.truth_failures]
    checked = sum(r.truth_checked for r in results)
    passed = sum(r.truth_passed for r in results)
    print(
        f"suites run: {len(results)}   below 90% coverage: {len(below)}   "
        f"with errors: {len(failed)}   ground truth: {passed}/{checked} exact"
    )
    return 1 if (below or failed or mismatched) else 0


if __name__ == "__main__":
    sys.exit(main())

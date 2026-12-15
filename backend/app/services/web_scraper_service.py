"""Web scraping service for extracting leads from websites."""
import ipaddress
import re
import socket
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup, Tag

# `div.card @title` -> read the title attribute instead of the text.
_ATTR_SUFFIX = re.compile(r"\s*@([A-Za-z_:][-\w:.]*)\s*$")
# Legacy form kept working: `h3 a[href]` / `img[src]`.
_LEGACY_ATTR_SUFFIX = re.compile(r"\[(href|src)\]\s*$")


@dataclass
class ScrapeError:
    """One thing that went wrong, in terms the operator can act on.

    `severity` separates "the run failed" from "the run finished, but you
    should look at this". Both are reported; only errors make a run unhealthy.
    """

    url: str
    stage: str          # fetch | parse | robots
    kind: str           # http_404, rate_limited, dns, timeout, blocked, ...
    message: str
    status_code: Optional[int] = None
    severity: str = "error"   # error | warning

    @property
    def is_error(self) -> bool:
        return self.severity == "error"

    def as_dict(self) -> Dict:
        return {
            "url": self.url,
            "stage": self.stage,
            "kind": self.kind,
            "message": self.message,
            "status_code": self.status_code,
            "severity": self.severity,
        }


@dataclass
class ScrapeResult:
    """Outcome of a scrape run.

    Returned instead of a bare list so a caller can tell the difference
    between "the page had no matching records" and "the site refused us".
    Those produced identical empty lists before, and a failed run was being
    recorded as a completed one with zero leads.
    """

    records: List[Dict[str, str]] = field(default_factory=list)
    pages_scraped: int = 0
    pages_requested: int = 0
    errors: List[ScrapeError] = field(default_factory=list)

    @property
    def hard_errors(self) -> List[ScrapeError]:
        return [e for e in self.errors if e.is_error]

    @property
    def warnings(self) -> List[ScrapeError]:
        return [e for e in self.errors if not e.is_error]

    @property
    def ok(self) -> bool:
        """No failure. Warnings do not make a run unhealthy."""
        return not self.hard_errors

    @property
    def short_pages(self) -> bool:
        """Fewer pages came back than were asked for."""
        return self.pages_scraped < self.pages_requested

    @property
    def partial(self) -> bool:
        """Got some data, but not everything that was asked for."""
        return bool(self.records) and (bool(self.errors) or self.short_pages)

    def summary(self) -> str:
        pages = (
            f"{self.pages_scraped} of {self.pages_requested} page(s)"
            if self.short_pages
            else f"{self.pages_scraped} page(s)"
        )
        base = f"Scraped {len(self.records)} records from {pages}."

        if not self.errors:
            return base
        head = (self.hard_errors or self.errors)[0]
        if not self.records:
            return f"Scrape failed: {head.kind} — {head.message}"
        return f"{base} {head.kind} — {head.message}"

    def as_dict(self) -> Dict:
        return {
            "records": self.records,
            "pages_scraped": self.pages_scraped,
            "pages_requested": self.pages_requested,
            "errors": [e.as_dict() for e in self.errors],
            "ok": self.ok,
            "partial": self.partial,
            "summary": self.summary(),
        }


class BlockedAddress(requests.RequestException):
    """A hop (the URL or a redirect target) points inside the network."""


def safe_request(method: str, url: str, max_redirects: int = 5, **kwargs) -> requests.Response:
    """requests.request with the SSRF guard applied to every redirect hop.

    ponytail: resolves DNS twice (check, then connect), so a rebinding DNS
    server can still swap the IP between them; pin the validated IP in a
    transport adapter if targets come from untrusted users.
    """
    kwargs["allow_redirects"] = False
    for _ in range(max_redirects + 1):
        allowed, why = is_public_host(url)
        if not allowed:
            raise BlockedAddress(why)
        response = requests.request(method, url, **kwargs)
        if not response.is_redirect:
            return response
        url = urljoin(url, response.headers["Location"])
    raise requests.TooManyRedirects(f"More than {max_redirects} redirects.")


def is_public_host(url: str) -> Tuple[bool, str]:
    """Reject targets that point back inside the network.

    `target_url` is operator-supplied and fetched server-side, so without this
    a scraper pointed at http://169.254.169.254/latest/meta-data/ would put
    cloud instance credentials straight into run.results, which the API hands
    back. Blocks loopback, link-local, private and reserved ranges.
    """
    parts = urlparse(url)
    if parts.scheme not in ("http", "https"):
        return False, f"Only http and https are supported, not '{parts.scheme}'."

    host = parts.hostname
    if not host:
        return False, "The URL has no host."

    try:
        infos = socket.getaddrinfo(host, parts.port or (443 if parts.scheme == "https" else 80))
    except socket.gaierror:
        # Let the normal fetch path report an unresolvable host.
        return True, ""

    for info in infos:
        address = ipaddress.ip_address(info[4][0])
        if (
            address.is_private
            or address.is_loopback
            or address.is_link_local
            or address.is_reserved
            or address.is_multicast
            or address.is_unspecified
        ):
            return False, (
                f"'{host}' resolves to {address}, which is inside the private or "
                "reserved address space. Scraping internal addresses is not allowed."
            )

    return True, ""


def _split_selector(selector: str) -> Tuple[str, Optional[str]]:
    """Split `sel @attr` (or legacy `sel[href]`) into (selector, attribute)."""
    match = _ATTR_SUFFIX.search(selector)
    if match:
        return selector[: match.start()].strip(), match.group(1)

    match = _LEGACY_ATTR_SUFFIX.search(selector)
    if match:
        # The bracket stays in the CSS — `a[href]` is also a valid filter.
        return selector.strip(), match.group(1)

    return selector.strip(), None


class WebScraperService:
    """Service for web scraping operations."""

    # Politeness: a fixed gap between page requests.
    PAGE_DELAY_SECONDS = 1.5
    # 429/503 get one retry after the server's Retry-After (capped).
    MAX_RETRY_WAIT_SECONDS = 30

    def __init__(self, respect_robots: bool = True):
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            )
        }
        self.respect_robots = respect_robots
        self._robots_cache: Dict[str, Optional[RobotFileParser]] = {}

    # ------------------------------------------------------------------ fetch

    def _robots_allows(self, url: str) -> Optional[bool]:
        """True/False if robots.txt is readable, None if it can't be checked."""
        parts = urlparse(url)
        root = f"{parts.scheme}://{parts.netloc}"

        if root not in self._robots_cache:
            allowed, _ = is_public_host(root)
            if not allowed:
                self._robots_cache[root] = None
                return None
            parser = RobotFileParser()
            parser.set_url(urljoin(root, "/robots.txt"))
            try:
                # RobotFileParser.read() uses urllib with no timeout, so a
                # slow-loris robots.txt would hang the worker indefinitely.
                response = safe_request(
                    "GET", urljoin(root, "/robots.txt"), headers=self.headers, timeout=10
                )
                if response.status_code >= 400:
                    parser.parse([])  # nothing published -> allow
                else:
                    parser.parse(response.text.splitlines())
            except Exception:
                parser = None  # type: ignore[assignment]
            self._robots_cache[root] = parser

        parser = self._robots_cache[root]
        if parser is None:
            return None
        return parser.can_fetch(self.headers["User-Agent"], url)

    def _fetch(self, url: str) -> Tuple[Optional[requests.Response], Optional[ScrapeError]]:
        """Fetch one page, classifying any failure."""
        allowed, why = is_public_host(url)
        if not allowed:
            return None, ScrapeError(
                url=url, stage="fetch", kind="blocked_address", message=why
            )

        try:
            response = safe_request("GET", url, headers=self.headers, timeout=30)

            # Back off once on an explicit throttle, then give up cleanly.
            if response.status_code in (429, 503):
                wait = response.headers.get("Retry-After")
                delay = min(
                    int(wait) if (wait or "").isdigit() else 5,
                    self.MAX_RETRY_WAIT_SECONDS,
                )
                time.sleep(delay)
                response = safe_request("GET", url, headers=self.headers, timeout=30)
                if response.status_code in (429, 503):
                    return None, ScrapeError(
                        url=url,
                        stage="fetch",
                        kind="rate_limited",
                        status_code=response.status_code,
                        message=(
                            f"Still throttled after waiting {delay}s. Reduce max_pages "
                            "or try again later."
                        ),
                    )

            if response.status_code in (401, 403):
                return None, ScrapeError(
                    url=url,
                    stage="fetch",
                    kind="blocked",
                    status_code=response.status_code,
                    message="The site refused the request. It may block automated traffic.",
                )

            if response.status_code == 404:
                return None, ScrapeError(
                    url=url,
                    stage="fetch",
                    kind="http_404",
                    status_code=404,
                    message="Page not found. Check the target URL.",
                )

            response.raise_for_status()
            return response, None

        except BlockedAddress as exc:
            return None, ScrapeError(
                url=url, stage="fetch", kind="blocked_address", message=str(exc)
            )
        except requests.Timeout:
            return None, ScrapeError(
                url=url, stage="fetch", kind="timeout",
                message="The site did not respond within 30 seconds.",
            )
        except requests.exceptions.SSLError as exc:
            return None, ScrapeError(
                url=url, stage="fetch", kind="tls",
                message=f"TLS handshake failed — check the certificate. {exc.__class__.__name__}",
            )
        except requests.exceptions.ProxyError as exc:
            return None, ScrapeError(
                url=url, stage="fetch", kind="proxy",
                message=f"The proxy refused the connection. {exc.__class__.__name__}",
            )
        except requests.ConnectionError as exc:
            # SSLError/ProxyError are ConnectionError subclasses and are caught
            # above; what is left is a genuine resolve-or-connect failure.
            cause = str(getattr(exc, "args", [""])[0])
            resolve = "NameResolution" in cause or "getaddrinfo" in cause
            return None, ScrapeError(
                url=url, stage="fetch",
                kind="dns" if resolve else "connection_refused",
                message=(
                    "Could not resolve the host name."
                    if resolve
                    else "The host refused the connection or is unreachable."
                ),
            )
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else None
            return None, ScrapeError(
                url=url, stage="fetch", kind=f"http_{status or 'error'}",
                status_code=status, message=str(exc),
            )
        except requests.RequestException as exc:
            return None, ScrapeError(
                url=url, stage="fetch", kind="request_failed", message=str(exc),
            )

    # ----------------------------------------------------------------- scrape

    def scrape(
        self,
        url: str,
        selectors: Dict[str, str],
        pagination_enabled: bool = False,
        pagination_selector: Optional[str] = None,
        max_pages: int = 1,
    ) -> ScrapeResult:
        """Scrape a URL using CSS selectors, reporting what happened."""
        result = ScrapeResult(pages_requested=max(1, max_pages))
        current_url = url
        seen_urls = {url}

        if self.respect_robots:
            allowed = self._robots_allows(url)
            if allowed is False:
                result.errors.append(
                    ScrapeError(
                        url=url, stage="robots", kind="disallowed_by_robots",
                        message=(
                            "robots.txt disallows this path for automated clients. "
                            "Scrape a source that permits it, or get written permission."
                        ),
                    )
                )
                return result

        while current_url and result.pages_scraped < result.pages_requested:
            response, error = self._fetch(current_url)
            if error:
                result.errors.append(error)
                break

            try:
                soup = BeautifulSoup(response.content, "html.parser")
                result.records.extend(self._extract_data(soup, selectors))
            except Exception as exc:  # malformed markup, bad selector, ...
                result.errors.append(
                    ScrapeError(
                        url=current_url, stage="parse", kind="parse_failed",
                        message=f"{exc.__class__.__name__}: {exc}",
                    )
                )
                break

            result.pages_scraped += 1

            if not (
                pagination_enabled
                and pagination_selector
                and result.pages_scraped < result.pages_requested
            ):
                break

            next_page = self._find_next_page(soup, pagination_selector, current_url)
            if not next_page:
                # Ran out of pages before reaching max_pages. Benign when the
                # listing genuinely ended, but identical in shape to a site
                # redesign that broke the pagination selector — which would
                # silently cut yield to one page while the run still read as a
                # clean success. Record it so the operator can tell.
                result.errors.append(
                    ScrapeError(
                        url=current_url,
                        stage="parse",
                        kind="pagination_exhausted",
                        severity="warning",
                        message=(
                            f"No next-page link matched '{pagination_selector}' after "
                            f"{result.pages_scraped} of {result.pages_requested} pages. "
                            "Either the listing ended, or the selector no longer matches."
                        ),
                    )
                )
                break
            if next_page in seen_urls:
                # A "next" link pointing back at a page we already read would
                # otherwise loop and duplicate every record on it.
                result.errors.append(
                    ScrapeError(
                        url=next_page, stage="parse", kind="pagination_loop",
                        message="Pagination link points to an already-scraped page; stopping.",
                    )
                )
                break

            seen_urls.add(next_page)
            current_url = next_page
            time.sleep(self.PAGE_DELAY_SECONDS)

        return result

    def scrape_url(self, *args, **kwargs) -> List[Dict[str, str]]:
        """Records only. Prefer `scrape()`, which also reports failures."""
        return self.scrape(*args, **kwargs).records

    # ---------------------------------------------------------------- extract

    @staticmethod
    def _value_from(element: Tag, attribute: Optional[str]) -> str:
        if attribute:
            value = element.get(attribute, "")
            if isinstance(value, list):  # e.g. class="a b"
                value = " ".join(value)
            return (value or "").strip()
        return element.get_text(strip=True)

    def _extract_data(
        self, soup: BeautifulSoup, selectors: Dict[str, str]
    ) -> List[Dict[str, str]]:
        """Extract data from parsed HTML using CSS selectors.

        Two modes:
        1. Item-based, when `_container` is set — one record per matched node.
        2. Single-page — one record from the whole document.

        A field whose selector matches nothing is returned as "" rather than
        omitted, so downstream code sees a consistent shape and a missing
        field is visible instead of silently absent.
        """
        parsed = {
            field_name: _split_selector(selector)
            for field_name, selector in selectors.items()
            if field_name != "_container"
        }

        container_selector = selectors.get("_container")
        results: List[Dict[str, str]] = []

        if container_selector:
            for container in soup.select(container_selector):
                item = {
                    name: (
                        self._value_from(el, attr)
                        if (el := container.select_one(sel))
                        else ""
                    )
                    for name, (sel, attr) in parsed.items()
                }
                if any(item.values()):
                    results.append(item)
        else:
            item = {
                name: (
                    self._value_from(el, attr) if (el := soup.select_one(sel)) else ""
                )
                for name, (sel, attr) in parsed.items()
            }
            if any(item.values()):
                results.append(item)

        return results

    def _find_next_page(
        self, soup: BeautifulSoup, selector: str, current_url: str
    ) -> Optional[str]:
        """Find the next page URL using the pagination selector."""
        sel, attr = _split_selector(selector)
        next_element = soup.select_one(sel)
        if not next_element:
            return None

        next_url = next_element.get(attr or "href")
        if isinstance(next_url, list):
            next_url = next_url[0] if next_url else None
        if not next_url:
            return None

        return urljoin(current_url, next_url)

    # ------------------------------------------------------------------ utils

    def test_selectors(self, url: str, selectors: Dict[str, str]) -> Dict:
        """Preview what the selectors would extract, without saving."""
        result = self.scrape(url, selectors)

        if result.errors and not result.records:
            head = result.errors[0]
            return {
                "success": False,
                "error": head.message,
                "error_kind": head.kind,
                "status_code": head.status_code,
                "results_count": 0,
                "preview": [],
                "message": result.summary(),
            }

        # Which fields actually resolved? This is the fastest way to spot a
        # selector that silently matches nothing.
        sample = result.records[:5]
        coverage = {
            name: sum(1 for r in result.records if r.get(name))
            for name in sample[0].keys()
        } if sample else {}

        return {
            "success": True,
            "results_count": len(result.records),
            "preview": sample,
            "field_coverage": coverage,
            "message": result.summary(),
        }

    def validate_url(self, url: str) -> bool:
        """Validate that URL is accessible."""
        try:
            response = safe_request("HEAD", url, headers=self.headers, timeout=10)
            if response.status_code < 400:
                return True
            response = safe_request("GET", url, headers=self.headers, timeout=10)
            return response.status_code < 400
        except requests.RequestException:
            return False

    def get_page_title(self, url: str) -> Optional[str]:
        """Get page title for preview."""
        try:
            response = safe_request("GET", url, headers=self.headers, timeout=10)
            soup = BeautifulSoup(response.content, "html.parser")
            title = soup.find("title")
            return title.get_text(strip=True) if title else None
        except (requests.RequestException, Exception):
            return None

"""The only code that talks to the internet.

Identifies itself honestly, obeys robots.txt for web pages, refuses internal
addresses on every redirect hop, caps size and time, and treats a refusal as
final: there is no fallback that tries to get around one.
"""
import ipaddress
import socket
import threading
import time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import certifi
import urllib3

USER_AGENT = "GlobalStartupRadar/1.0 (personal job research; low volume)"
MAX_BYTES = 15_000_000
MIN_INTERVAL_SECONDS = 5
_last_request: dict[str, float] = {}
_lock = threading.Lock()


class FetchError(Exception):
    def __init__(self, code: str, message: str, retryable: bool = False, denied: bool = False,
                 retry_after: int | None = None):
        super().__init__(message)
        self.code, self.message = code, message
        self.retryable, self.denied, self.retry_after = retryable, denied, retry_after


def check_public(url: str) -> tuple[urllib3.util.Url, str]:
    """Refuse anything but a public http(s) host on a normal port.

    Returns the parsed URL and the checked IP. `_open` connects using exactly
    these, so there is no second parse or DNS lookup that could disagree.
    """
    if "\\" in url or any(c.isspace() or ord(c) < 32 for c in url):
        raise FetchError("bad_url", "That is not a valid URL.")
    try:
        parts = urllib3.util.parse_url(url)
    except urllib3.exceptions.HTTPError:
        raise FetchError("bad_url", "That is not a valid URL.")
    if parts.scheme not in ("http", "https") or not parts.host or parts.auth:
        raise FetchError("bad_url", "Only plain http and https URLs are supported.")
    if parts.port not in (None, 80, 443):
        raise FetchError("bad_url", "Only the standard web ports are allowed.")
    try:
        infos = socket.getaddrinfo(parts.host.strip("[]"), None, type=socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError):
        raise FetchError("dns", f"Could not find the host '{parts.host}'.", retryable=True)
    addresses = [ipaddress.ip_address(info[4][0]) for info in infos]
    if not addresses or not all(ip.is_global for ip in addresses):
        raise FetchError("blocked_address", "That address is inside a private network.")
    return parts, str(min(addresses, key=lambda ip: ip.version))  # IPv4 first


def _open(parts: urllib3.util.Url, ip: str) -> urllib3.BaseHTTPResponse:
    """GET from that IP, with the hostname kept for Host, SNI and the certificate. Ignores proxies."""
    timeout = urllib3.Timeout(connect=10, read=30)
    if parts.scheme == "https":
        host = parts.host.strip("[]")
        pool = urllib3.HTTPSConnectionPool(ip, parts.port or 443, timeout=timeout, cert_reqs="CERT_REQUIRED",
                                           ca_certs=certifi.where(), server_hostname=host, assert_hostname=host)
    else:
        pool = urllib3.HTTPConnectionPool(ip, parts.port or 80, timeout=timeout)
    return pool.urlopen("GET", parts.request_uri, redirect=False, retries=False, preload_content=False,
                        headers={"Host": parts.netloc, "User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})


def _wait_turn(host: str) -> None:
    with _lock:
        now = time.monotonic()
        at = max(now, _last_request.get(host, float("-inf")) + MIN_INTERVAL_SECONDS)
        _last_request[host] = at
    time.sleep(at - now)


def _get(url: str, max_redirects: int = 3) -> tuple[int, bytes, str, dict]:
    """GET with every hop checked. Returns (status, body, final_url, headers)."""
    for _ in range(max_redirects + 1):
        parts, ip = check_public(url)
        _wait_turn(parts.host)
        try:
            r = _open(parts, ip)
            try:
                location = r.headers.get("Location")
                if r.status in (301, 302, 303, 307, 308) and location:
                    url = urljoin(url, location)
                    continue
                body = b""
                deadline = time.monotonic() + 60
                for chunk in r.stream(65536, decode_content=True):
                    body += chunk
                    if len(body) > MAX_BYTES or time.monotonic() > deadline:
                        raise FetchError("too_large", "The response was too large or too slow.")
                return r.status, body, url, dict(r.headers)
            finally:
                r.close()
        except urllib3.exceptions.HTTPError as exc:
            raise FetchError("network", f"Request failed ({type(exc).__name__}).", retryable=True)
    raise FetchError("redirects", "Too many redirects.")


def _raise_for_status(status: int, headers: dict) -> None:
    if status in (401, 403):
        raise FetchError("denied", f"The site refused access (HTTP {status}).", denied=True)
    if status == 404:
        raise FetchError("not_found", "Nothing was found at that address (HTTP 404).")
    if status == 429 or status >= 500:
        after = headers.get("Retry-After", "")
        raise FetchError(f"http_{status}", f"The site is busy (HTTP {status}).", retryable=True,
                         retry_after=int(after) if after.isdigit() else None)
    if status != 200:
        raise FetchError(f"http_{status}", f"Unexpected response (HTTP {status}).")


def fetch_api(url: str) -> bytes:
    """A documented public API. robots.txt governs crawling pages, not these."""
    status, body, _, headers = _get(url)
    _raise_for_status(status, headers)
    return body


def _check_robots(url: str) -> None:
    status, body, _, _ = _get(urljoin(url, "/robots.txt"))
    if status in (401, 403) or status >= 500:
        raise FetchError("robots", "robots.txt could not be read, so the page was not fetched.", denied=True)
    if status != 200:
        return  # none published
    rules = RobotFileParser()
    rules.parse(body.decode("utf-8", "replace").splitlines())
    if not rules.can_fetch(USER_AGENT, url):
        raise FetchError("robots", "The site's robots.txt asks automated tools not to read this page.", denied=True)


def fetch_page(url: str) -> tuple[bytes, str]:
    """One web page the owner asked for. Returns (html, final_url)."""
    check_public(url)
    _check_robots(url)
    status, body, final, headers = _get(url)
    _raise_for_status(status, headers)
    if urlparse(final).hostname != urlparse(url).hostname:
        _check_robots(final)
    if "html" not in headers.get("Content-Type", "").lower():
        raise FetchError("not_html", "That address is not a web page.")
    return body, final

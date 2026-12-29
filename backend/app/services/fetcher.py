"""The only code that talks to the internet.

Identifies itself honestly, obeys robots.txt for web pages, refuses internal
addresses on every redirect hop, caps size and time, and treats a refusal as
final: there is no fallback that tries to get around one.
"""
import http.client
import ipaddress
import socket
import threading
import time
from collections.abc import Mapping
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import certifi
import urllib3
from urllib3.connection import HTTPConnection, HTTPSConnection

from ..core.config import settings

USER_AGENT = "GlobalStartupRadar/1.0 (personal job research; low volume)"
MAX_BYTES = 15_000_000
DEADLINE_SECONDS = 60
MIN_INTERVAL_SECONDS = 5
# Sites whose terms rule out automated reading. Open these yourself and paste the text.
MANUAL_ONLY = ("linkedin.com", "indeed.com", "glassdoor.com", "wellfound.com", "upwork.com", "contra.com",
               "peopleperhour.com", "crunchbase.com", "dealroom.co", "f6s.com", "welcometothejungle.com",
               "workinstartups.com", "producthunt.com", "indiehackers.com", "ycombinator.com")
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
    if not settings.DISCOVERY_ENABLED:  # here, so no caller can forget it
        raise FetchError("discovery_off", "Internet access is off. Set DISCOVERY_ENABLED=true in backend/.env and restart the backend.")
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


def _open(parts: urllib3.util.Url, ip: str):
    """Connect to that IP, with the hostname kept for SNI and the certificate. Ignores proxies."""
    if parts.scheme == "https":
        host = parts.host.strip("[]")
        conn = HTTPSConnection(ip, parts.port or 443, timeout=10, cert_reqs="CERT_REQUIRED",
                               ca_certs=certifi.where(), server_hostname=host, assert_hostname=host)
    else:
        conn = HTTPConnection(ip, parts.port or 80, timeout=10)
    conn.connect()
    return conn


def _exchange(parts: urllib3.util.Url, ip: str) -> tuple[int, bytes, Mapping]:
    """One GET. The whole exchange, headers included, must finish by the deadline.

    A socket timeout restarts with every byte, so a server that drips data can
    outlast it. The watchdog shuts the socket instead, which wakes any read.
    """
    conn = _open(parts, ip)
    expired = threading.Event()

    def cut(sock=conn.sock):
        expired.set()
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
    watchdog = threading.Timer(DEADLINE_SECONDS, cut)
    watchdog.daemon = True
    watchdog.start()
    try:
        conn.request("GET", parts.request_uri, preload_content=False, headers={
            "Host": parts.netloc, "User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
        r = conn.getresponse()
        body = b""
        if not r.headers.get("Location"):
            for chunk in r.stream(65536, decode_content=True):
                body += chunk
                if len(body) > MAX_BYTES:
                    raise FetchError("too_large", "The response was too large.")
        # A cut connection can look like a normal end of data, so ask the watchdog.
        if expired.is_set():
            raise FetchError("too_slow", "The site took too long to answer.", retryable=True)
        return r.status, body, r.headers
    except (urllib3.exceptions.HTTPError, http.client.HTTPException, OSError, AttributeError, ValueError):
        if expired.is_set():
            raise FetchError("too_slow", "The site took too long to answer.", retryable=True)
        raise
    finally:
        watchdog.cancel()
        conn.close()


def _wait_turn(host: str) -> None:
    with _lock:
        now = time.monotonic()
        at = max(now, _last_request.get(host, float("-inf")) + MIN_INTERVAL_SECONDS)
        _last_request[host] = at
    time.sleep(at - now)


def _get(url: str, max_redirects: int = 3) -> tuple[int, bytes, str, Mapping]:
    """GET with every hop checked. Returns (status, body, final_url, headers)."""
    for _ in range(max_redirects + 1):
        parts, ip = check_public(url)
        _wait_turn(parts.host)
        try:
            status, body, headers = _exchange(parts, ip)
        except (urllib3.exceptions.HTTPError, http.client.HTTPException, OSError) as exc:
            raise FetchError("network", f"Request failed ({type(exc).__name__}).", retryable=True)
        location = headers.get("Location")
        if status in (301, 302, 303, 307, 308) and location:
            url = urljoin(url, location)
            continue
        return status, body, url, headers
    raise FetchError("redirects", "Too many redirects.")


def _raise_for_status(status: int, headers: Mapping) -> None:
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


def is_manual_only(url: str) -> bool:
    host = urlparse(url).hostname or ""
    return any(host == site or host.endswith("." + site) for site in MANUAL_ONLY)


def _check_robots(url: str) -> None:
    if is_manual_only(url):
        raise FetchError("manual_only", f"{urlparse(url).hostname} doesn't allow automated reading.", denied=True)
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

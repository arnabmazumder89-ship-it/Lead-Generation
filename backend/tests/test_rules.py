"""Eligibility, scoring, skills, parsing and URL safety. No database."""
import json
import socket

import pytest

from app.core.config import ollama_problem
from app.services import adapters, fetcher, scoring
from app.services.eligibility import JobFacts, assess
from app.services.skills import find_requirements, find_skills


@pytest.mark.parametrize("expected,text,kw", [
    ("confirmed_worldwide", "We hire contractors worldwide.", {}),
    ("confirmed_worldwide", "You can work from anywhere.", {}),
    ("confirmed_worldwide", "Anything", {"location": "Remote - Worldwide"}),
    ("confirmed_india", "Open to candidates in the US, Canada or India.", {}),
    ("confirmed_india", "Anything", {"location": "Bengaluru, India", "workplace": "Hybrid"}),
    ("conditional", "We hire contractors worldwide. Four hours overlap with CET required.", {}),
    ("restricted", "Remote (US only).", {}),
    ("restricted", "Remote worldwide role, but applicants must be located in the United States.", {}),
    ("restricted", "You must have the right to work in the UK.", {}),
    ("restricted", "UK residents only.", {}),
    ("restricted", "Work from anywhere in the US.", {}),
    ("restricted", "We hire worldwide, excluding India.", {}),
    ("restricted", "Anything", {"location": "Remote - Germany"}),
    ("restricted", "Anything", {"location": "Berlin", "workplace": "OnSite"}),
    ("unknown", "Fully remote team.", {"location": "Remote"}),
    ("unknown", "Our role is to support customers worldwide.", {}),
    ("unknown", "Come and join us only if you love React.", {}),
    ("unknown", "Our engineering team is based in India.", {}),
    ("unknown", "Based in Indiana? Say hello.", {}),
])
def test_geography(expected, text, kw):
    assert assess(JobFacts("Engineer", text, **kw)).geography == expected


@pytest.mark.parametrize("expected,fit,text,kind", [
    ("compatible", 1.0, "5-10 hours per week", "Contract"),
    ("compatible", 1.0, "Part-time, 8 hrs a week", ""),
    ("unknown", 0.5, "Scope to be agreed", "Contract"),
    ("unknown", 0.5, "Freelance help wanted", ""),
    ("unknown", 0.0, "A great job", ""),
    ("unknown", 0.5, "Our tool saves teams 10 hours per week", "Contract"),
    ("incompatible", 0.0, "Anything", "FullTime"),
    ("incompatible", 0.0, "Anything", "Full-time"),
    ("incompatible", 0.0, "20-30 hours per week", "PartTime"),
    ("incompatible", 0.0, "This is a full-time contract role", "Contract"),
])
def test_engagement(expected, fit, text, kind):
    v = assess(JobFacts("Engineer", text, employment_type=kind))
    assert (v.engagement, v.engagement_fit) == (expected, fit)


def test_evidence_spans_are_literal():
    job = JobFacts("Engineer", "We hire contractors worldwide.\n5 hours per week.", "Remote", "Remote", "Contract")
    findings = assess(job).findings
    assert {job.text[f.start:f.end] for f in findings} >= {"hire contractors worldwide", "5 hours per week"}


def test_score_matches_the_spec_example():
    parts = dict(zip(scoring.WEIGHTS, (.85, 1, .5, 1, .7, 1)))
    assert scoring.fit(parts) == 82
    assert scoring.fit(dict.fromkeys(scoring.WEIGHTS, 1)) == 100


def test_skills_and_requirements():
    assert {"React", "RAG", "PostgreSQL"} <= find_skills("React, RAG and Postgres").keys()
    assert not find_skills("We react to storage needs, go far, and stay swift.")
    reqs = find_requirements("Requirements:\nReact\nNice to have:\nPython\nYou will need:\nDjango")
    assert {k: v["must_have"] for k, v in reqs.items()} == {"React": True, "Python": False, "Django": True}
    assert scoring.skill_match(reqs, {"React"}) == 2 / 5
    assert scoring.skill_match({}, {"React"}) == 0


def test_board_parsers():
    gh = {"jobs": [
        {"id": 1, "title": "Dev", "absolute_url": "https://x.co/1", "location": {"name": "Remote"},
         "content": "&lt;p&gt;Use &lt;strong&gt;React&lt;/strong&gt; daily&lt;/p&gt;&lt;script&gt;bad()&lt;/script&gt;"},
        {"id": 2, "title": "Bad link", "absolute_url": "javascript:alert(1)"}, {"title": "no id"}]}
    jobs, skipped = adapters.parse_board("greenhouse", json.dumps(gh).encode())
    assert (jobs[0].facts.description, skipped) == ("Use React daily", 2)

    lever = [{"id": "a", "text": "Dev", "hostedUrl": "https://x.co/a", "workplaceType": "remote",
              "categories": {"commitment": "Contract", "allLocations": ["London", "India"]},
              "descriptionPlain": "Hi", "lists": [{"text": "Need", "content": "<li>React</li>"}], "createdAt": 1700000000000}]
    job = adapters.parse_board("lever", json.dumps(lever).encode())[0][0]
    assert (job.facts.location, job.facts.description) == ("London; India", "Hi\nNeed:\nReact")
    assert job.published_at.year == 2023

    ashby = {"jobs": [
        {"title": "Dev", "jobUrl": "https://x.co/b", "location": "Remote", "employmentType": "Contract",
         "workplaceType": "Remote", "descriptionPlain": "Hi", "address": {"postalAddress": {"addressCountry": "India"}},
         "compensation": {"summaryComponents": [{"compensationType": "Salary", "minValue": 50, "currencyCode": "USD"}]}},
        {"title": "Hidden", "jobUrl": "https://x.co/c", "isListed": False}]}
    jobs, skipped = adapters.parse_board("ashby", json.dumps(ashby).encode())
    assert (len(jobs), skipped, jobs[0].facts.location, jobs[0].pay_min) == (1, 0, "Remote; India", 50)
    for bad in (b"{}", b"nope", b'{"jobs": 3}'):
        with pytest.raises((ValueError, KeyError)):
            adapters.parse_board("greenhouse", bad)


@pytest.mark.parametrize("url", [
    "http://127.0.0.1/", "http://2130706433/", "http://[::1]/", "http://169.254.169.254/latest", "http://10.0.0.1/",
    "http://[::ffff:127.0.0.1]/", "http://100.64.0.1/", "file:///etc/passwd", "http://example.com:5432/", "http://localhost/",
    "http://127.0.0.1\\@example.com/", "http://user@example.com/", "http://example.com/ a", "http://example.com\n/",
])
def test_internal_addresses_are_refused(url):
    with pytest.raises(fetcher.FetchError):
        fetcher.check_public(url)


class FakeResponse:
    def __init__(self, status=200, body=b"", headers=None):
        self.status, self.body, self.headers = status, body, headers or {}

    def close(self): pass
    def stream(self, *a, **k): yield self.body


@pytest.fixture
def web(monkeypatch):
    pages, seen = {}, []

    def get(parts, ip):
        assert ip == "93.184.216.34"
        seen.append(parts.url)
        return pages[parts.url]

    def resolve(host, port, *a, **k):
        ip = host if host[0].isdigit() else "93.184.216.34"
        return [(socket.AF_INET, 1, 6, "", (ip, port))]
    monkeypatch.setattr(fetcher, "_open", get)
    monkeypatch.setattr(fetcher.socket, "getaddrinfo", resolve)
    monkeypatch.setattr(fetcher, "MIN_INTERVAL_SECONDS", 0)
    return pages, seen


def test_redirect_to_internal_address_is_refused(web):
    pages, seen = web
    pages["https://a.com/"] = FakeResponse(302, headers={"Location": "http://169.254.169.254/"})
    with pytest.raises(fetcher.FetchError, match="private network"):
        fetcher.fetch_api("https://a.com/")
    assert seen == ["https://a.com/"]


def test_connects_to_the_checked_address():
    """The name does not resolve, so this only works if the given IP is dialled."""
    import http.server
    import threading

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = f"{self.headers['Host']} {self.path}".encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a): pass
    with http.server.HTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        host = f"pinned.invalid:{server.server_port}"
        r = fetcher._open(fetcher.urllib3.util.parse_url(f"http://{host}/a?b=1"), "127.0.0.1")
        assert r.data.decode() == f"{host} /a?b=1"
        server.shutdown()


def test_robots_is_obeyed(web):
    pages, seen = web
    pages["https://a.com/robots.txt"] = FakeResponse(body=b"User-agent: *\nDisallow: /private")
    pages["https://a.com/job"] = FakeResponse(body=b"<p>hi</p>", headers={"Content-Type": "text/html"})
    assert fetcher.fetch_page("https://a.com/job")[0] == b"<p>hi</p>"
    with pytest.raises(fetcher.FetchError, match="robots"):
        fetcher.fetch_page("https://a.com/private/job")
    assert "https://a.com/private/job" not in seen


@pytest.mark.parametrize("status,denied,retryable", [(403, True, False), (404, False, False), (429, False, True), (503, False, True)])
def test_status_handling(web, status, denied, retryable):
    web[0]["https://a.com/"] = FakeResponse(status, headers={"Retry-After": "120"})
    with pytest.raises(fetcher.FetchError) as e:
        fetcher.fetch_api("https://a.com/")
    assert (e.value.denied, e.value.retryable) == (denied, retryable)


def test_only_local_models():
    assert ollama_problem("http://localhost:11434/v1", "gemma4:12b") is None
    assert ollama_problem("http://localhost:11434", "minimax-m2.5:cloud")
    assert ollama_problem("https://ollama.example.com", "gemma4:12b")


def test_ollama_call(monkeypatch):
    from app.services import drafting

    class Reply:
        def raise_for_status(self): pass
        def json(self): return {"message": {"content": "{}"}}
    sent = {}
    monkeypatch.setattr(drafting.settings, "OLLAMA_BASE_URL", "http://localhost:11434/v1")  # old setting still works
    monkeypatch.setattr(drafting.requests, "post", lambda url, **kw: sent.update(url=url, **kw) or Reply())
    assert drafting._ask_model([{"role": "user", "content": "x"}]) == "{}"
    assert sent["url"] == "http://localhost:11434/api/chat"
    assert sent["json"]["stream"] is False and sent["json"]["format"]["required"] == ["subject", "body", "claims"]

    def slow(*a, **k):
        raise drafting.requests.Timeout()
    monkeypatch.setattr(drafting.requests, "post", slow)
    with pytest.raises(drafting.DraftError, match="did not answer"):
        drafting._ask_model([])

"""CSV import and search."""
import json
from datetime import timedelta

import pytest

from sqlalchemy import update

from app import worker
from app.core.time_utils import utcnow
from app.models import Opportunity, Run
from app.services import adapters, fetcher, prospects
from test_app import API, PROFILE, codes, confirm_all, ok


@pytest.mark.parametrize("url,expected", [
    ("https://jobs.lever.co/acme/123?x=1", ("lever", "acme")),
    ("https://jobs.eu.lever.co/acme", ("lever_eu", "acme")),
    ("https://job-boards.greenhouse.io/acme/jobs/1", ("greenhouse", "acme")),
    ("https://boards.greenhouse.io/embed/job_board?for=acme", ("greenhouse", "acme")),
    ("https://jobs.ashbyhq.com/Acme%20Labs/uuid", ("ashby", "Acme%20Labs")),
    ("https://jobs.lever.co/", None),
    ("https://jobs.lever.co.evil.example/acme", None),
    ("https://acme.com/jobs", None),
    ("javascript://jobs.lever.co/acme/%0aalert(1)", None),
    ("https://[bad/acme", None),
])
def test_detect_board(url, expected):
    assert adapters.detect_board(url) == expected


@pytest.mark.parametrize("url", ["https://www.linkedin.com/jobs/1", "https://uk.indeed.com/x"])
def test_manual_only_sites_are_never_fetched(monkeypatch, url):
    monkeypatch.setattr(fetcher, "check_public", lambda u: None)
    monkeypatch.setattr(fetcher, "_exchange", lambda *a: pytest.fail("fetched"))
    with pytest.raises(fetcher.FetchError, match="doesn't allow"):
        fetcher.fetch_page(url)


CSV = '''\ufeffCompany,URL,Website,Job_Title,Description
Acme,https://jobs.lever.co/acme/1,https://acme.com,,
Acme,https://jobs.lever.co/ACME/2,,,
"Beta, Inc",https://beta.com/jobs/1,,Senior React Contractor,"We hire contractors worldwide.
React, 5 hours per week."
Gamma,https://gamma.com/careers,,,

Delta,javascript:alert(1),,,
,https://nameless.com,,,
Epsilon,,,,
'''


def test_csv_import(client):
    confirm_all(client)
    result = ok(client.post(f"{API}/imports/csv", json={"text": CSV}))
    errors = result.pop("errors")
    assert result == {"boards": 1, "jobs": 1, "links": 1, "duplicates": 1}
    assert [e["line"] for e in errors] == [8, 9, 10]  # real line numbers, despite the two-line cell
    [source] = ok(client.get(f"{API}/sources"))["items"]
    assert (source["company"], source["board"], source["enabled"]) == ("Acme", "acme", False)
    [job] = ok(client.get(f"{API}/opportunities"))["items"]
    assert (job["company"], job["geography"], job["engagement"]) == ("Beta, Inc", "confirmed_worldwide", "compatible")
    assert ok(client.get(f"{API}/opportunities/{job['id']}"))["trust_level"] == "owner_supplied"
    [link] = ok(client.get(f"{API}/prospects"))["items"]
    assert (link["company_name"], link["kind"]) == ("Gamma", None)
    # Importing again changes nothing.
    again = ok(client.post(f"{API}/imports/csv", json={"text": CSV}))
    assert (again["boards"], again["links"], again["duplicates"]) == (0, 0, 3)
    assert ok(client.get(f"{API}/opportunities"))["total"] == 1


@pytest.mark.parametrize("text", ["", "a,b\n1,2", 'company,url\n"broken', "company,url\n" + "A,https://a.com\n" * 501])
def test_bad_csv_is_refused(client, text):
    assert client.post(f"{API}/imports/csv", json={"text": text}).status_code == 422


def test_search(client, monkeypatch):
    monkeypatch.setattr(prospects.settings, "SEARXNG_URL", "")
    assert client.post(f"{API}/searches", json={"query": "react jobs", "provider": "web"}).status_code == 409
    monkeypatch.setattr(prospects.settings, "SEARXNG_URL", "https://search.example.com")
    assert "this machine" in client.post(f"{API}/searches", json={"query": "react jobs", "provider": "web"}).json()["detail"]
    monkeypatch.setattr(prospects.settings, "SEARXNG_URL", "http://127.0.0.1:8888")
    reply = {"results": [
        {"url": "https://jobs.ashbyhq.com/acme/1", "title": "React at Acme", "content": "Remote worldwide"},
        {"url": "https://jobs.ashbyhq.com/acme/2", "title": "Another at Acme"},
        {"url": "https://beta.com/jobs/1", "title": "Contract dev", "content": "x"},
        {"url": "https://www.indeed.com/q-react", "title": "2,000 jobs"},
        {"url": "javascript:alert(1)", "title": "bad"}], "unresponsive_engines": [["brave", "timeout"]]}
    monkeypatch.setattr(prospects, "_query_searxng", lambda q: reply)
    find = lambda: ok(client.post(f"{API}/searches", json={"query": "react jobs", "provider": "web"}))
    assert find() == {"found": 5, "added": 2, "failed_engines": ["brave"], "where": "the web"}
    items = ok(client.get(f"{API}/prospects"))["items"]
    assert [i["kind"] for i in items] == ["ashby", None]  # readable boards first
    assert ok(client.get(f"{API}/opportunities"))["total"] == 0  # a snippet is not a job

    ok(client.patch(f"{API}/prospects/{items[1]['id']}", json={"status": "dismissed"}))
    ok(client.post(f"{API}/sources", json={"company_name": "Acme", "kind": "ashby", "board": "acme"}), 201)
    assert ok(client.get(f"{API}/prospects"))["items"] == []
    assert find()["added"] == 0  # neither the added nor the dismissed one returns

    reply["results"] = []
    assert "brave" in client.post(f"{API}/searches", json={"query": "react jobs", "provider": "web"}).json()["detail"]


def test_hacker_news_search(client, monkeypatch):
    def fetch(url):
        assert url.startswith("https://hn.algolia.com/api/v1/")
        if "search_by_date" in url:
            hits = [{"objectID": "9", "title": "Ask HN: Who wants to be hired? (May)"}, {"objectID": "7", "title": "Ask HN: Who is hiring? (May)"},
                    {"objectID": "6", "title": "Ask HN: Who is hiring? (April)"}]
        else:
            assert "story_7%2Cstory_6" in url
            post = lambda i, text, parent=7: {"objectID": str(i), "parent_id": parent, "comment_text": text, "created_at_i": 1_700_000_000 - i}
            hits = [
                post(1, "Acme | React Dev | Remote worldwide | Contract<p>We hire contractors worldwide, 5-10 hrs&#x2F;week. React."),
                post(2, 'Beta | Dev<p><a href="https:&#x2F;&#x2F;jobs.lever.co&#x2F;beta&#x2F;1">apply</a>'),
                post(3, "APPLICATIONS CLOSED<p>Gamma | Dev"),
                post(4, "Is this remote?", parent=1),
                post(5, "SEEKING WORK | React | Remote"),
                post(10, "SEEKING FREELANCE - Egypt"),
                post(8, "ACME | React Dev | Remote worldwide | Contract<p>Last month's copy.", parent=6),
                post(9, "Delta | React Dev | Remote (US only)", parent=6),
                post(6, 'Evil | Dev<p><a href="javascript://jobs.lever.co/evil/%0aalert(1)">apply</a>')]
        return json.dumps({"hits": hits}).encode()
    monkeypatch.setattr(fetcher, "fetch_api", fetch)
    result = ok(client.post(f"{API}/searches", json={"query": "react"}))
    assert (result["found"], result["added"]) == (8, 4)
    items = ok(client.get(f"{API}/prospects"))["items"]
    assert all(i["url"].startswith("https://") for i in items)
    assert (items[0]["company_name"], items[0]["geography"], items[0]["engagement"]) == ("Acme", "confirmed_worldwide", "compatible")
    assert (items[-1]["company_name"], items[-1]["geography"]) == ("Delta", "restricted")  # sinks, but is not hidden
    ok(client.patch(f"{API}/prospects/{items[-1]['id']}", json={"status": "dismissed"}))
    assert all(i["url"].startswith("https://news.ycombinator.com/item?id=") for i in items)  # never a link from the post
    post = items[0]
    assert (post["company_name"], post["url"]) == ("Acme", "https://news.ycombinator.com/item?id=1")
    # The post's own text becomes the job, marked unverified.
    job = ok(client.post(f"{API}/opportunities", json={"company_name": "Acme", "url": post["url"], "title": "React Dev",
                                                       "description": post["snippet"]}), 201)["id"]
    detail = ok(client.get(f"{API}/opportunities/{job}"))
    assert (detail["geography"], detail["engagement"], detail["trust_level"]) == ("confirmed_worldwide", "compatible", "owner_supplied")
    assert len(ok(client.get(f"{API}/prospects"))["items"]) == 2


def test_only_web_links_are_queued(db):
    for url in ("javascript:alert(1)", "javascript://jobs.lever.co/a", "data:text/html,x", "nope"):
        assert prospects.add(db, url, "x", "test") is False


def test_pitches(client, db, monkeypatch):
    posts = {
        1: "Acme (YC S24) | Senior Engineer | REMOTE | Full-time<p>Founding team. React, Python and FastAPI.",
        2: "Beta | Engineer | Remote (US only) | Full-time<p>React and Python.",
        3: "Gamma | Engineer | Berlin | ONSITE | Full-time<p>React and Python.",
        4: "Delta | Engineer | REMOTE | Full-time<p>React, Rust, Kafka, Terraform and Kotlin.",
        6: "ACME | Another Engineer | REMOTE | Full-time<p>React and Python.",
        5: "Echo | Engineer | Remote worldwide | Contract<p>React and Python."}

    def fetch(url):
        if "/items/" in url:
            return json.dumps({"id": 1, "text": posts[1]}).encode()
        if "author_whoishiring" in url:
            return json.dumps({"hits": [{"objectID": "7", "title": "Ask HN: Who is hiring? (May)"}]}).encode()
        return json.dumps({"hits": [{"objectID": str(i), "parent_id": 7, "comment_text": t, "created_at_i": 1_700_000_000}
                                    for i, t in posts.items()]}).encode()
    monkeypatch.setattr(fetcher, "fetch_api", fetch)
    find = lambda: client.post(f"{API}/pitches/find")
    assert "Confirm at least two skills" in find().json()["detail"]
    confirm_all(client)
    ok(client.put(f"{API}/profile", json=PROFILE))
    assert ok(find()) == {"found": 1, "added": 1}
    assert ok(find()) == {"found": 1, "added": 0}
    data = ok(client.get(f"{API}/prospects"))
    [pitch] = data["pitches"]
    assert (pitch["company_name"], pitch["pitch"]["early"]) == ("Acme", True)
    assert {"React", "Python"} <= set(pitch["pitch"]["skills"])

    opp = ok(client.post(f"{API}/prospects/{pitch['id']}/pitch"), 201)["id"]
    detail = ok(client.get(f"{API}/opportunities/{opp}"))
    assert (detail["engagement"], detail["excluded"], detail["is_pitch"]) == ("incompatible", False, True)
    assert "different offer" in detail["draft"]["body"] and "based in India?" in detail["draft"]["body"]
    assert opp in [o["id"] for o in ok(client.get(f"{API}/opportunities"))["items"]]
    assert ok(client.get(f"{API}/prospects"))["pitches"] == []
    # Hours and an unstated country are what the message asks about, so they do not block it.
    assert codes(client, opp) == set()
    ok(client.post(f"{API}/searches", json={"query": "react"}))
    jobs = ok(client.get(f"{API}/prospects"))["items"]
    assert jobs[0]["company_name"] == "Echo"  # already asks for a contractor, so it is a job, not a pitch
    # A post that now excludes India stops it.
    db.execute(update(Opportunity).values(geographic_status="restricted"))
    db.commit()
    assert codes(client, opp) == {"GEOGRAPHY"}
    assert client.post(f"{API}/opportunities/{opp}/draft", json={}).status_code == 409


def himalayas_job(slug="react-dev", company="Acme", **kw):
    now = utcnow().timestamp()
    cslug = company.lower().replace(" ", "-")
    guid = f"https://himalayas.app/companies/{cslug}/jobs/{slug}"
    return {"guid": guid, "applicationLink": guid + "?utm_source=api", "title": "React Developer", "companyName": company,
            "employmentType": "Contractor", "locationRestrictions": [], "description": "<p>React work.</p>",
            "pubDate": now - 86400, "expiryDate": now + 86400 * 30, "minSalary": None, "maxSalary": None,
            "currency": "USD", "salaryPeriod": "annual", **kw}


def test_himalayas(client, db, monkeypatch):
    jobs = [
        himalayas_job(),
        himalayas_job("react-dev-2", title="React  developer!"),  # a repost of the same job
        himalayas_job("go-dev", title="Go Developer", description="Golang only."),  # none of the owner's skills
        himalayas_job("old", title="Old React", expiryDate=1),
        himalayas_job("paid", title="Paid React", minSalary=10, maxSalary=20, salaryPeriod="hourly"),
        himalayas_job("full", title="Busy React", description="React. This is full-time.", pubDate=utcnow().timestamp() - 86400 * 20),
        himalayas_job("india", "Beta", title="React Lead", locationRestrictions=["Germany", "India"]),
        himalayas_job("bad", "Evil", guid="https://evil.example/companies/a/jobs/b"),
        himalayas_job("trainer", "Mercor", title="React Expert"),
        himalayas_job("link", "Gamma", title="React Guru", applicationLink="javascript:alert(1)")]
    lookups = {}

    def fetch(url):
        assert url.startswith("https://himalayas.app/jobs/api/")
        if "/search?" in url:
            assert "employment_type=Contractor%2CPart+Time" in url
            return json.dumps({"jobs": jobs if "worldwide=true" in url else []}).encode()
        result = lookups[url.rsplit("/", 1)[1]]
        if isinstance(result, Exception):
            raise result
        return json.dumps({"job": result}).encode()
    monkeypatch.setattr(fetcher, "fetch_api", fetch)
    confirm_all(client)
    find = lambda: ok(client.post(f"{API}/searches", json={"query": "react", "provider": "himalayas"}))
    result = find()
    assert (result["found"], result["added"], find()["added"]) == (7, 6, 0)

    show = lambda **p: ok(client.get(f"{API}/opportunities", params=p))
    titles = lambda **p: {o["title"] for o in show(**p)["items"]}
    everything = {"React Developer", "Paid React", "Busy React", "React Lead", "React Guru"}
    assert titles() == everything and show()["ai_training"] == 1
    assert titles(include_ai_training=True) == everything | {"React Expert"}
    assert titles(posted_days=7) == everything - {"Busy React"} == titles(hours="no_full_time")
    assert titles(min_pay=50) == everything - {"Paid React"}  # unstated pay is not low pay
    assert titles(min_pay=15) == everything
    limited = show(per_company=1)
    assert (limited["total"], limited["more_from_companies"]) == (3, 2)
    items = {o["title"]: o for o in show()["items"]}
    assert items["React Lead"]["geography"] == "confirmed_india"
    assert items["React Guru"]["url"] == "https://himalayas.app/companies/gamma/jobs/link"
    assert items["React Developer"]["url"].endswith("?utm_source=api")
    company = f"{API}/companies/{items['React Developer']['company_id']}"
    ok(client.patch(company, json={"hidden": True}))
    assert titles() == {"React Lead", "React Guru"} and titles(include_hidden=True) == everything
    ok(client.patch(company, json={"hidden": False}))

    # Rechecked after a day: closed if gone, kept if live, and left alone if the site has trouble.
    assert not worker.run_daily()
    db.execute(update(Opportunity).values(status="dismissed"))
    db.execute(update(Opportunity).where(Opportunity.title.in_(("React Lead", "Paid React")))
               .values(status="open", last_verified_at=utcnow() - timedelta(days=2)))
    db.commit()
    lookups.update(india=fetcher.FetchError("http_410", "gone"), paid=jobs[4])
    assert worker.run_daily() and worker.run_daily() and not worker.run_daily()
    assert titles() == {"Paid React"}
    db.execute(update(Opportunity).where(Opportunity.title == "Paid React").values(last_verified_at=utcnow() - timedelta(days=2)))
    db.commit()
    lookups["paid"] = fetcher.FetchError("http_503", "busy", retryable=True)
    monkeypatch.setattr(worker, "_recheck_after", utcnow())
    assert not worker.run_daily() and titles() == {"Paid React"}
    assert worker._recheck_after > utcnow() + timedelta(minutes=50)


def test_nothing_is_fetched_while_discovery_is_off(client, monkeypatch):
    monkeypatch.setattr(fetcher.settings, "DISCOVERY_ENABLED", False)
    monkeypatch.setattr(fetcher.socket, "getaddrinfo", lambda *a, **k: pytest.fail("reached the network"))
    for fetch in (fetcher.fetch_api, fetcher.fetch_page):
        with pytest.raises(fetcher.FetchError, match="Internet access is off"):
            fetch("https://example.com/")


def test_daily_searches(client, monkeypatch):
    calls = []

    def fake(db, provider, query):
        calls.append(query)
        if query == "bad":
            raise prospects.SearchError("Hacker News is down")
        return {"added": 2}
    monkeypatch.setattr(prospects, "search", fake)
    ok(client.post(f"{API}/saved-searches", json={"queries": ["React  Contract", "react contract", "bad"]}), 201)
    monkeypatch.setattr(worker.settings, "DISCOVERY_ENABLED", False)
    assert not worker.run_daily() and not calls  # nothing goes out while discovery is off
    monkeypatch.setattr(worker.settings, "DISCOVERY_ENABLED", True)
    assert worker.run_daily() and worker.run_daily()
    assert not worker.run_daily()  # not again today
    assert sorted(calls) == ["bad", "react contract"]
    daily = {d["query"]: d for d in ok(client.get(f"{API}/prospects"))["daily"]}
    assert daily["react contract"]["added"] == 2 and daily["react contract"]["last_run_at"]
    assert daily["bad"]["error"] == "Hacker News is down"
    ok(client.delete(f"{API}/saved-searches/{daily['bad']['id']}"))
    ok(client.post(f"{API}/saved-searches/run"), 202)
    assert worker.run_daily() and not worker.run_daily()
    assert client.post(f"{API}/saved-searches", json={"queries": [f"q{i}" for i in range(20)]}).status_code == 409
    assert len(ok(client.get(f"{API}/prospects"))["daily"]) == 1


def test_boards_are_read_daily(client, db):
    source = ok(client.post(f"{API}/sources", json={"company_name": "Acme", "kind": "lever", "board": "acme"}), 201)
    count = lambda: len(ok(client.get(f"{API}/runs")))
    worker.run_daily()
    assert count() == 0  # off until its terms are reviewed
    ok(client.patch(f"{API}/sources/{source['id']}", json={"enabled": True, "terms_reviewed": True}))
    worker.run_daily()
    db.execute(update(Run).values(status="failed"))
    db.commit()
    worker.run_daily()
    assert count() == 1  # already tried today
    db.execute(update(Run).values(created_at=utcnow() - timedelta(hours=25)))
    db.commit()
    worker.run_daily()
    assert count() == 2


def test_heading_location():
    assert prospects.heading_location("Acme | Dev | Seattle | ONSITE or Remote (US) | $150k") == "ONSITE or Remote (US)"
    assert prospects.heading_location("Remote React jobs") == ""


def test_suggested_queries_hold_only_skills():
    assert "React contract" in prospects.suggest_queries(["React", "Azure"])["hackernews"]
    assert prospects.suggest_queries([])["web"]

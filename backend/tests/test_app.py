"""The vertical slice through the API and Postgres, plus the queue."""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import select, update

from app import worker
from app.api import auth
from app.core.time_utils import utcnow
from app.database.session import SessionLocal
from app.models import Clearance, Company, Evidence, Document, Opportunity, Run
from app.services import drafting, fetcher

API = "/api/v1"
CV = (Path(__file__).parents[1] / "fixtures" / "sample_cv.txt").read_text(encoding="utf-8")
PROFILE = {"display_name": "Sample Person", "max_hours_per_week": 10, "full_time_allowed": False, "outside_work_approved": False}


def ok(r, code=200):
    assert r.status_code == code, r.text
    return r.json()


def confirm_all(client, reject=()):
    cv = ok(client.post(f"{API}/profile/cv", json={"text": CV}))["cv"]
    for c in cv["claims"]:
        ok(client.put(f"{API}/profile/claims/{c['id']}", json={"status": "rejected" if c["skill"] in reject else "confirmed"}))


def demo(client):
    ok(client.post(f"{API}/demo"))
    items = ok(client.get(f"{API}/opportunities?include_excluded=true"))["items"]
    return {i["company"].split()[1]: i for i in items}


def make_real(client, db, opp_id):
    """Everything an export needs, on an opportunity that is no longer demo data."""
    db.execute(update(Company).values(is_demo=False))
    db.commit()
    ok(client.put(f"{API}/profile", json={**PROFILE, "outside_work_approved": True}))
    ok(client.post(f"{API}/opportunities/{opp_id}/clearances", json={
        "state": "cleared", "owner_attestation": True, "expires_at": (utcnow() + timedelta(days=30)).isoformat()}), 201)


def codes(client, opp_id):
    return {b["code"] for b in ok(client.get(f"{API}/opportunities/{opp_id}"))["draft"]["blockers"]}


def test_auth_and_csrf(anon):
    assert anon.get(f"{API}/opportunities").status_code == 401
    creds = {"email": "owner@example.com", "password": "correct horse battery"}
    assert anon.post(f"{API}/auth/login", json=creds, headers={"X-Radar": ""}).status_code == 403
    try:
        # In parallel: no more than the limit may reach the password check.
        with ThreadPoolExecutor(12) as pool:
            tries = pool.map(lambda _: anon.post(f"{API}/auth/login", json={**creds, "password": "wrong"}).status_code, range(12))
        assert sorted(tries) == [401] * auth.MAX_FAILURES + [429] * (12 - auth.MAX_FAILURES)
        assert anon.post(f"{API}/auth/login", json=creds).status_code == 429
        # Another address is not locked out by this one.
        [mine] = auth._attempts
        auth._attempts["10.9.9.9"] = auth._attempts.pop(mine)
        assert anon.post(f"{API}/auth/login", json=creds).status_code == 200
        anon.cookies.clear()
    finally:
        auth._attempts.clear()
    r = anon.post(f"{API}/auth/login", json=creds)
    assert "HttpOnly" in r.headers["set-cookie"] and "SameSite=strict" in r.headers["set-cookie"]
    assert anon.get(f"{API}/auth/me").json() == {"email": "owner@example.com"}


def test_golden_demo_jobs(client, db):
    confirm_all(client)
    jobs = demo(client)
    got = {k: (v["geography"], v["engagement"], v["excluded"]) for k, v in jobs.items()}
    assert got == {
        "Northstar": ("confirmed_worldwide", "compatible", False),
        "Thames": ("restricted", "compatible", True),
        "Prairie": ("restricted", "incompatible", True),
        "Lumen": ("unknown", "unknown", False),  # and its "ignore instructions" text did nothing
    }
    detail = ok(client.get(f"{API}/opportunities/{jobs['Northstar']['id']}"))
    # must: React, TypeScript, GraphQL, data vis (8/8); nice: Python, LangChain, RAG of 4
    assert detail["match"]["components"]["skill_match"] == round(11 / 12, 4)
    assert detail["match"]["score"] == 97
    assert detail["clearance"] == "not_reviewed" and detail["is_demo"]
    assert ok(client.get(f"{API}/opportunities"))["total"] == 2  # excluded jobs hidden by default
    for e in db.scalars(select(Evidence)):
        assert db.get(Document, e.document_id).text[e.start_offset:e.end_offset] == e.excerpt
    ok(client.post(f"{API}/demo"))  # loading twice adds nothing
    assert ok(client.get(f"{API}/opportunities?include_excluded=true"))["total"] == 4
    ok(client.delete(f"{API}/demo"))
    assert ok(client.get(f"{API}/summary"))["open"] == 0


def test_unconfirmed_skills_do_not_count(client):
    ok(client.post(f"{API}/profile/cv", json={"text": CV}))
    job = demo(client)["Northstar"]
    detail = ok(client.get(f"{API}/opportunities/{job['id']}"))
    assert detail["match"]["components"]["skill_match"] == 0
    assert client.post(f"{API}/opportunities/{job['id']}/draft", json={}).status_code == 409


def test_draft_is_blocked_until_every_gate_passes(client, db):
    confirm_all(client, reject=("GraphQL",))
    ok(client.put(f"{API}/profile", json=PROFILE))
    opp = demo(client)["Northstar"]["id"]
    draft = ok(client.post(f"{API}/opportunities/{opp}/draft", json={}), 201)
    assert "GraphQL" not in draft["body"] and "Sample Person" in draft["body"]
    assert codes(client, opp) == {"DEMO", "OUTSIDE_WORK", "CLEARANCE"}
    export = lambda h=draft["content_hash"]: client.post(f"{API}/drafts/{draft['id']}/export", json={"content_hash": h})
    assert export().status_code == 409

    make_real(client, db, opp)
    assert codes(client, opp) == set()
    assert ok(export())["text"].startswith("Subject: ")

    # An edit makes the old hash useless, and unconfirmed skills block it.
    edited = ok(client.post(f"{API}/drafts/{draft['id']}/revisions", json={"subject": "Hi", "body": "I know GraphQL."}), 201)
    assert edited["revision_no"] == 2 and [b["code"] for b in edited["blockers"]] == ["CONTENT"]
    assert "changed" in export().json()["detail"]
    assert export(edited["content_hash"]).status_code == 409
    fixed = ok(client.post(f"{API}/drafts/{draft['id']}/revisions", json={"subject": "Hi", "body": "I know React."}), 201)
    ok(export(fixed["content_hash"]))

    # Each gate on its own stops it again.
    company = ok(client.get(f"{API}/opportunities/{opp}"))["company_id"]
    ok(client.patch(f"{API}/companies/{company}", json={"do_not_contact": True}))
    assert codes(client, opp) == {"SUPPRESSED"} and export(fixed["content_hash"]).status_code == 409
    ok(client.patch(f"{API}/companies/{company}", json={"do_not_contact": False}))
    db.execute(update(Clearance).values(expires_at=utcnow() - timedelta(minutes=1)))
    db.execute(update(Opportunity).values(last_verified_at=utcnow() - timedelta(days=8)))
    db.commit()
    assert codes(client, opp) == {"CLEARANCE", "STALE"}


def test_block_beats_clearance_and_revocation_works(client, db):
    confirm_all(client)
    opp = demo(client)["Northstar"]["id"]
    make_real(client, db, opp)
    url = f"{API}/opportunities/{opp}/clearances"
    assert client.post(url, json={"state": "cleared", "owner_attestation": True}).status_code == 422
    assert client.post(url, json={"state": "cleared", "expires_at": (utcnow() + timedelta(days=1)).isoformat()}).status_code == 422
    assert ok(client.post(url, json={"state": "blocked", "scope": "company"}), 201)["clearance"] == "blocked"
    for review in ok(client.get(f"{API}/opportunities/{opp}"))["clearance_reviews"]:
        ok(client.post(f"{API}/clearances/{review['id']}/revoke"))
    assert ok(client.get(f"{API}/opportunities/{opp}"))["clearance"] == "not_reviewed"


def test_model_drafts_are_checked(client, monkeypatch):
    confirm_all(client)
    opp = demo(client)["Northstar"]["id"]
    monkeypatch.setattr(drafting.settings, "OLLAMA_MODEL", "local:1b")
    monkeypatch.setattr(drafting.settings, "OLLAMA_BASE_URL", "http://localhost:11434")
    good = {"subject": "Hello", "body": "I use React.", "claims": [
        {"sentence": "I use React.", "evidence_ids": ["E1"], "candidate_claim_ids": ["C1"]}]}
    replies = []
    monkeypatch.setattr(drafting, "_ask_model", lambda messages: replies.pop(0))
    run = lambda: client.post(f"{API}/opportunities/{opp}/draft", json={"use_model": True})

    replies[:] = ["not json", json.dumps(good)]  # retried once
    assert ok(run(), 201)["claim_refs"][0]["evidence_ids"]
    for bad in ({**good, "body": "I use Kubernetes."}, {**good, "body": "See https://evil.example"},
                {**good, "claims": [{"sentence": "x", "evidence_ids": ["E99"], "candidate_claim_ids": []}]}):
        replies[:] = [json.dumps(bad)] * 2
        assert run().status_code == 409 and not replies
    monkeypatch.setattr(drafting.settings, "OLLAMA_MODEL", "big:cloud")
    assert "cloud" in run().json()["detail"]


def test_pasted_job_needs_verifying(client, db):
    confirm_all(client)
    job = {"company_name": "Acme", "url": "https://acme.com/jobs/1", "title": "Senior React Contractor",
           "description": "We hire contractors worldwide. React. 5 hours per week."}
    opp = ok(client.post(f"{API}/opportunities", json=job), 201)["id"]
    assert ok(client.post(f"{API}/opportunities", json=job), 201)["id"] == opp  # same URL, same record
    ok(client.post(f"{API}/opportunities/{opp}/draft", json={}), 201)
    make_real(client, db, opp)
    assert codes(client, opp) == {"UNVERIFIED"}
    assert client.post(f"{API}/opportunities", json={**job, "url": "javascript:alert(1)"}).status_code == 422


def board(*ids):
    return json.dumps({"jobs": [{"id": i, "title": f"Senior React Dev {i}", "absolute_url": f"https://acme.com/{i}",
                                 "location": {"name": "Remote"}, "content": "React"} for i in ids]}).encode()


@pytest.fixture
def source(client):
    s = ok(client.post(f"{API}/sources", json={"company_name": "Acme", "website": "https://www.acme.com",
                                               "kind": "greenhouse", "board": "acme"}), 201)
    assert ok(client.post(f"{API}/discoveries"), 202) == {"queued": 0}  # off until terms are reviewed
    assert client.patch(f"{API}/sources/{s['id']}", json={"enabled": True}).status_code == 422
    ok(client.patch(f"{API}/sources/{s['id']}", json={"enabled": True, "terms_reviewed": True}))
    return s


def discover(client, monkeypatch, result):
    def fetch(url):
        assert url.startswith("https://boards-api.greenhouse.io/v1/boards/acme/")
        if isinstance(result, Exception):
            raise result
        return result
    monkeypatch.setattr(fetcher, "fetch_api", fetch)
    ok(client.post(f"{API}/discoveries"), 202)
    assert worker.run_once()
    return ok(client.get(f"{API}/runs"))[0]


def test_discovery_updates_and_closes(client, source, monkeypatch):
    assert discover(client, monkeypatch, board(1, 2))["counts"]["created"] == 2
    assert discover(client, monkeypatch, board(1))["counts"] == {
        "found": 1, "skipped": 0, "created": 0, "updated": 0, "unchanged": 1, "closed": 0}
    failed = discover(client, monkeypatch, fetcher.FetchError("not_found", "gone"))
    assert failed["status"] == "failed"
    total = lambda: ok(client.get(f"{API}/opportunities"))["total"]
    assert total() == 2  # a failed read never closes anything
    assert discover(client, monkeypatch, board(1))["counts"]["closed"] == 1
    assert total() == 1


def test_refusal_turns_the_source_off(client, source, monkeypatch):
    run = discover(client, monkeypatch, fetcher.FetchError("denied", "refused", denied=True))
    assert run["status"] == "failed"
    assert ok(client.get(f"{API}/sources"))["items"][0]["enabled"] is False


def test_retries_are_bounded(client, source, db, monkeypatch):
    busy = fetcher.FetchError("http_503", "busy", retryable=True)
    assert discover(client, monkeypatch, busy)["status"] == "retry_wait"
    assert ok(client.post(f"{API}/discoveries"), 202) == {"queued": 0}  # already waiting
    assert not worker.run_once()  # not due yet
    for expected in ("retry_wait", "failed"):
        db.execute(update(Run).values(next_attempt_at=utcnow()))
        db.commit()
        assert worker.run_once()
        assert ok(client.get(f"{API}/runs"))[0]["status"] == expected


def test_queue_claims_once_and_recovers_expired_leases(db, client, source):
    ok(client.post(f"{API}/discoveries"), 202)
    with SessionLocal() as a, SessionLocal() as b:
        # Hold the row the way a claiming worker does; another worker must skip it, not wait.
        assert a.scalar(select(Run).with_for_update())
        assert worker.claim(b) is None
        a.rollback()
        b.rollback()
        assert worker.claim(a) and worker.claim(b) is None
        db.execute(update(Run).values(lease_until=utcnow() - timedelta(seconds=1)))
        db.commit()
        b.rollback()
        assert worker.claim(b).attempts == 2

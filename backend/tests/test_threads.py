from datetime import datetime, timedelta

from app.models import Thread, ThreadStatus, utcnow


def _setup(client, company="Glean"):
    cid = client.post("/companies", json={"name": company}).json()["company"]["id"]
    con = client.post(f"/companies/{cid}/contacts",
                      json={"name": "Ada", "type": "engineer"}).json()["contact"]
    role = client.post(f"/companies/{cid}/roles", json={"title": "FDE"}).json()
    return cid, con["id"], role["id"]


def _send(client, contact_id, role_id=None, force=False):
    return client.post(f"/threads?force={str(force).lower()}", json={
        "contact_id": contact_id, "role_id": role_id, "channel": "linkedin",
        "hook_text": "loved the eval blog post", "body_snapshot": "hi..."})


def test_create_thread_starts_timer(client):
    _, con, role = _setup(client)
    r = _send(client, con, role)
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "messaged"
    assert body["followup_due"] is not None
    assert body["close_due"] is None


def test_dedup_same_role_blocked(client):
    _, con, role = _setup(client)
    _send(client, con, role)
    r = _send(client, con, role)
    assert r.status_code == 409
    assert r.json()["detail"]["error"] == "duplicate_ask"
    assert r.json()["detail"]["prior_thread"]["contact_id"] == con


def test_dedup_no_role_ask_blocked(client):
    _, con, _ = _setup(client)
    _send(client, con, None)
    assert _send(client, con, None).status_code == 409


def test_new_role_is_new_thread(client):
    cid, con, role = _setup(client)
    _send(client, con, role)
    role2 = client.post(f"/companies/{cid}/roles", json={"title": "SWE"}).json()
    assert _send(client, con, role2["id"]).status_code == 201


def test_force_overrides_dedup(client):
    _, con, role = _setup(client)
    _send(client, con, role)
    assert _send(client, con, role, force=True).status_code == 201


def test_exactly_one_followup(client):
    _, con, role = _setup(client)
    tid = _send(client, con, role).json()["id"]
    r = client.post(f"/threads/{tid}/followup")
    assert r.status_code == 200
    assert r.json()["status"] == "followed_up"
    assert r.json()["close_due"] is not None
    r2 = client.post(f"/threads/{tid}/followup")
    assert r2.status_code == 409


def test_reply_cancels_timers(client):
    _, con, role = _setup(client)
    tid = _send(client, con, role).json()["id"]
    r = client.post(f"/threads/{tid}/reply", json={"outcome": "referred"})
    assert r.json()["status"] == "replied"
    assert r.json()["outcome"] == "referred"
    assert client.post(f"/threads/{tid}/followup").status_code == 409


def test_no_response_persisted_on_read(client, session):
    _, con, role = _setup(client)
    tid = _send(client, con, role).json()["id"]
    t = session.get(Thread, tid)
    t.sent_at = utcnow() - timedelta(days=20)
    t.followup_sent_at = utcnow() - timedelta(days=10)
    t.status = ThreadStatus.FOLLOWED_UP
    session.add(t)
    session.commit()
    listed = client.get("/threads").json()
    assert listed[0]["status"] == "no_response"
    session.refresh(t)
    assert t.status == ThreadStatus.NO_RESPONSE


def test_due_only_filter(client, session):
    _, con, role = _setup(client)
    tid = _send(client, con, role).json()["id"]
    assert client.get("/threads?due_only=true").json() == []
    t = session.get(Thread, tid)
    t.sent_at = utcnow() - timedelta(days=6)
    session.add(t)
    session.commit()
    due = client.get("/threads?due_only=true").json()
    assert [d["id"] for d in due] == [tid]

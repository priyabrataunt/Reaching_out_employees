from datetime import date, timedelta

from app.models import TaskItem, TaskType, Thread, utcnow


def _wire(client, session):
    cid = client.post("/companies", json={"name": "Decagon"}).json()["company"]["id"]
    con = client.post(f"/companies/{cid}/contacts",
                      json={"name": "Ada", "type": "alumni"}).json()["contact"]
    role = client.post(f"/companies/{cid}/roles", json={
        "title": "Agent SWE", "date_posted": str(date.today())}).json()
    tid = client.post("/threads", json={
        "contact_id": con["id"], "role_id": role["id"], "channel": "linkedin",
        "body_snapshot": "hi"}).json()["id"]
    t = session.get(Thread, tid)
    t.sent_at = utcnow() - timedelta(days=6)
    session.add(t)
    session.commit()
    return cid, con, role, tid


def test_today_sections(client, session):
    cid, con, role, tid = _wire(client, session)
    session.add(TaskItem(type=TaskType.RECHECK, entity_type="company", entity_id=cid,
                         due_date=date.today() - timedelta(days=1)))
    session.add(TaskItem(type=TaskType.REJECTION_REPLY, entity_type="role",
                         entity_id=role["id"], due_date=date.today()))
    session.commit()
    body = client.get("/today").json()
    assert [t["id"] for t in body["followups_due"]] == [tid]
    assert body["followups_due"][0]["contact_name"] == "Ada"
    assert body["followups_due"][0]["company_name"] == "Decagon"
    assert [r["title"] for r in body["fresh_postings"]] == ["Agent SWE"]
    assert body["weekly"]["goal"] == 8
    assert len(body["rechecks_due"]) == 1
    assert len(body["rejection_replies"]) == 1
    assert body["funnel"]["sends"] == 1
    assert body["funnel"]["replies"] == 0


def test_funnel_counts_reply_and_referral(client, session):
    _, con, role, tid = _wire(client, session)
    client.post(f"/threads/{tid}/reply", json={"outcome": "referred"})
    f = client.get("/today").json()["funnel"]
    assert f == {"sends": 1, "replies": 1, "referrals": 1, "interviews": 0,
                 "reply_rate": 100.0}


def test_weekly_spray_warning(client, session):
    cid = client.post("/companies", json={"name": "Spray"}).json()["company"]["id"]
    for i in range(16):
        con = client.post(f"/companies/{cid}/contacts",
                          json={"name": f"P{i}", "type": "engineer"}).json()["contact"]
        client.post("/threads", json={"contact_id": con["id"], "channel": "email",
                                      "body_snapshot": "x"})
    w = client.get("/today").json()["weekly"]
    assert w["sent"] == 16 and "quality over spray" in w["warning"]


def test_settings_roundtrip(client):
    assert client.get("/settings").json()["followup_days"] == 6
    r = client.put("/settings", json={"followup_days": 7, "weekly_goal": 10})
    assert r.status_code == 200
    assert client.get("/settings").json()["followup_days"] == 7
    assert client.put("/settings", json={"followup_days": 9}).status_code == 422


def test_mark_task_done(client, session):
    session.add(TaskItem(type=TaskType.RECHECK, due_date=date.today()))
    session.commit()
    task_id = client.get("/today").json()["rechecks_due"][0]["id"]
    assert client.patch(f"/tasks/{task_id}", json={"done": True}).json()["done"] is True
    assert client.get("/today").json()["rechecks_due"] == []

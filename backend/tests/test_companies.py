from datetime import date, timedelta

from sqlmodel import select

from app.models import TaskItem, TaskType


def _mk(client, name, tier="bench", sponsorship="unverified", **kw):
    return client.post("/companies", json={
        "name": name, "tier": tier, "sponsorship_status": sponsorship, **kw})


def test_create_and_list(client):
    r = _mk(client, "Palantir", tier="T1", sponsorship="verified")
    assert r.status_code == 201
    assert r.json()["company"]["name"] == "Palantir"
    assert client.get("/companies").json()[0]["name"] == "Palantir"


def test_unverified_blocked_from_tiers(client):
    r = _mk(client, "Sierra", tier="T2", sponsorship="unverified")
    assert r.status_code == 422
    assert r.json()["detail"]["error"] == "verify_sponsorship_first"


def test_does_not_sponsor_blocked_from_tiers(client):
    r = _mk(client, "NoVisa Inc", tier="T1", sponsorship="does_not_sponsor")
    assert r.status_code == 422


def test_unverified_allowed_on_bench(client):
    assert _mk(client, "Sierra", tier="bench").status_code == 201


def test_tier1_overflow_warns(client):
    for i in range(5):
        assert _mk(client, f"T1-{i}", tier="T1", sponsorship="verified").status_code == 201
    r = _mk(client, "T1-6", tier="T1", sponsorship="verified")
    assert r.status_code == 201
    assert any("diluting" in w for w in r.json()["warnings"])


def test_small_startup_flag(client):
    r = _mk(client, "TinyAI", size_band="1-49")
    assert any("small startup" in w for w in r.json()["warnings"])


def test_patch_gate_applies(client):
    cid = _mk(client, "Harvey").json()["company"]["id"]
    r = client.patch(f"/companies/{cid}", json={"tier": "T2"})
    assert r.status_code == 422
    client.patch(f"/companies/{cid}", json={"sponsorship_status": "verified"})
    assert client.patch(f"/companies/{cid}", json={"tier": "T2"}).status_code == 200


def test_bench_move_creates_recheck(client, session):
    cid = _mk(client, "Writer", tier="T2", sponsorship="likely").json()["company"]["id"]
    r = client.post(f"/companies/{cid}/move", json={"tier": "bench"})
    assert r.status_code == 200
    c = r.json()["company"]
    assert c["status"] == "benched"
    assert c["recheck_date"] == str(date.today() + timedelta(days=30))
    task = session.exec(select(TaskItem).where(TaskItem.type == TaskType.RECHECK)).one()
    assert task.entity_id == cid


def test_search(client):
    _mk(client, "Databricks", tier="T1", sponsorship="verified")
    _mk(client, "Notion")
    hits = client.get("/companies", params={"q": "brick"}).json()
    assert [c["name"] for c in hits] == ["Databricks"]

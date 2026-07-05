from datetime import date, timedelta

from sqlmodel import select

from app.models import TaskItem, TaskType


def _company(client, name="Decagon"):
    return client.post("/companies", json={"name": name}).json()["company"]["id"]


def test_create_and_list_roles(client):
    cid = _company(client)
    r = client.post(f"/companies/{cid}/roles", json={
        "title": "Agent SWE New Grad",
        "url": "https://jobs.ashbyhq.com/decagon/x",
        "date_posted": str(date.today() - timedelta(days=1)),
    })
    assert r.status_code == 201
    assert r.json()["fresh"] is True
    roles = client.get(f"/companies/{cid}/roles").json()
    assert len(roles) == 1 and roles[0]["title"] == "Agent SWE New Grad"


def test_stale_posting_not_fresh(client):
    cid = _company(client)
    r = client.post(f"/companies/{cid}/roles", json={
        "title": "SWE", "date_posted": str(date.today() - timedelta(days=10))})
    assert r.json()["fresh"] is False


def test_applied_role_not_fresh(client):
    cid = _company(client)
    r = client.post(f"/companies/{cid}/roles", json={
        "title": "SWE", "date_posted": str(date.today()),
        "date_applied": str(date.today()), "status": "applied"})
    assert r.json()["fresh"] is False


def test_patch_status(client):
    cid = _company(client)
    rid = client.post(f"/companies/{cid}/roles", json={"title": "SWE"}).json()["id"]
    r = client.patch(f"/roles/{rid}", json={"status": "applied",
                                            "date_applied": str(date.today())})
    assert r.status_code == 200 and r.json()["status"] == "applied"


def test_rejection_creates_reply_task(client, session):
    cid = _company(client)
    rid = client.post(f"/companies/{cid}/roles", json={"title": "SWE"}).json()["id"]
    client.patch(f"/roles/{rid}", json={"status": "rejected"})
    task = session.exec(select(TaskItem)
                        .where(TaskItem.type == TaskType.REJECTION_REPLY)).one()
    assert task.entity_id == rid and task.done is False


def test_delete_role(client):
    cid = _company(client)
    rid = client.post(f"/companies/{cid}/roles", json={"title": "SWE"}).json()["id"]
    assert client.delete(f"/roles/{rid}").status_code == 204
    assert client.get(f"/companies/{cid}/roles").json() == []

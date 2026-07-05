def _company(client, name="Notion"):
    return client.post("/companies", json={"name": name}).json()["company"]["id"]


def _mk(client, cid, name, type_, same_school=False):
    return client.post(f"/companies/{cid}/contacts", json={
        "name": name, "type": type_, "same_school": same_school})


def test_priority_sort(client):
    cid = _company(client)
    _mk(client, cid, "Rec", "recruiter")
    _mk(client, cid, "Eng", "engineer")
    _mk(client, cid, "Alum", "alumni")
    _mk(client, cid, "HM", "hiring_manager")
    names = [c["name"] for c in client.get(f"/companies/{cid}/contacts").json()]
    assert names == ["Alum", "Eng", "HM", "Rec"]


def test_same_school_first_within_type(client):
    cid = _company(client)
    _mk(client, cid, "OtherAlum", "alumni")
    _mk(client, cid, "MySchool", "alumni", same_school=True)
    names = [c["name"] for c in client.get(f"/companies/{cid}/contacts").json()]
    assert names == ["MySchool", "OtherAlum"]


def test_soft_cap_warnings(client):
    cid = _company(client)
    for i in range(5):
        r = _mk(client, cid, f"C{i}", "engineer")
        assert r.json()["warnings"] == []
    r = _mk(client, cid, "C6", "engineer")
    assert any("typical is 3-5" in w for w in r.json()["warnings"])
    for i in range(14):
        r = _mk(client, cid, f"D{i}", "engineer")
    assert any("ceiling" in w for w in r.json()["warnings"])


def test_patch_and_delete(client):
    cid = _company(client)
    con = _mk(client, cid, "Ada", "engineer").json()["contact"]
    r = client.patch(f"/contacts/{con['id']}", json={"status": "messaged"})
    assert r.status_code == 200 and r.json()["status"] == "messaged"
    assert client.delete(f"/contacts/{con['id']}").status_code == 204

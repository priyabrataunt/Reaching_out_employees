def test_crud_and_fill(client):
    r = client.post("/templates", json={
        "name": "B2 engineer", "audience_type": "engineer",
        "body": "Hi {name} - saw {company}'s work. Here: {link}",
        "variables": "name,company,link"})
    assert r.status_code == 201
    tid = r.json()["id"]
    assert len(client.get("/templates").json()) == 1

    filled = client.post(f"/templates/{tid}/fill", json={
        "variables": {"name": "Ada", "company": "Glean"}}).json()
    assert filled["body"] == "Hi Ada - saw Glean's work. Here: {link}"
    assert filled["missing"] == ["link"]

    r = client.patch(f"/templates/{tid}", json={"name": "B2 v2"})
    assert r.json()["name"] == "B2 v2"
    assert client.delete(f"/templates/{tid}").status_code == 204

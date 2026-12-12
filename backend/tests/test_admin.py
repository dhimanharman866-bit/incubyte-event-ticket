from sqlalchemy import text


def test_customer_cannot_manage_events(client, customer, event, seed, database):
    event_id = seed()
    path = f"/api/events/{event_id}"
    for method, url, payload in [
        ("POST", "/api/events", event),
        ("PUT", path, event),
        ("DELETE", path, None),
        ("POST", path + "/add-seats", {"seats": 2}),
    ]:
        assert (
            client.request(method, url, json=payload, headers=customer).status_code
            == 403
        )
    with database.connect() as db:
        assert (
            db.scalar(text("SELECT seats FROM events WHERE id=:id"), {"id": event_id})
            == 4
        )


def test_admin_can_create_edit_add_seats_and_delete(client, admin, event, database):
    created = client.post("/api/events", json=event, headers=admin)
    assert created.status_code == 201
    path = f"/api/events/{created.json()['id']}"
    edited = client.put(path, json={**event, "venue": "Hall"}, headers=admin)
    assert edited.json()["venue"] == "Hall"
    assert (
        client.post(path + "/add-seats", json={"seats": 0}, headers=admin).status_code
        == 422
    )
    added = client.post(path + "/add-seats", json={"seats": 3}, headers=admin)
    assert added.json()["seats"] == 7
    assert client.delete(path, headers=admin).status_code == 204
    with database.connect() as db:
        assert (
            db.scalar(text("SELECT count(*) FROM events WHERE code=:code"), event) == 0
        )


def test_duplicate_code_on_create_and_edit_is_rejected(
    client, admin, event, seed, database
):
    seed(code=event["code"])
    other = seed()
    for method, path in [("POST", "/api/events"), ("PUT", f"/api/events/{other}")]:
        result = client.request(method, path, json=event, headers=admin)
        assert result.status_code == 409
        assert "code" in result.json()["detail"].lower()
    with database.connect() as db:
        assert (
            db.scalar(text("SELECT count(*) FROM events WHERE code=:code"), event) == 1
        )
        assert (
            db.scalar(text("SELECT code FROM events WHERE id=:id"), dict(id=other))
            != event["code"]
        )

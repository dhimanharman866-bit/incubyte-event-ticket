def test_my_bookings_only_returns_the_owners_tickets(client, customer, seed, identity):
    event_id = seed()
    stranger = identity()
    created = client.post(
        f"/api/events/{event_id}/book", headers=customer, json={"tickets": 2}
    )
    assert created.status_code == 201
    assert client.get("/api/bookings/me").status_code == 401
    response = client.get("/api/bookings/me", headers=customer)
    assert response.status_code == 200
    (booking,) = response.json()
    assert booking["id"] == created.json()["id"]
    assert booking["name"] == "Night Jazz" and booking["total_price"] == 65
    assert client.get("/api/bookings/me", headers=stranger).json() == []

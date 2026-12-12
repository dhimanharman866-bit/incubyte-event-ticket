import pytest
from sqlalchemy import text


@pytest.fixture
def purchase(client, customer, seed):
    event_id = seed()
    result = client.post(
        f"/api/events/{event_id}/book", headers=customer, json={"tickets": 2}
    )
    assert result.status_code == 201
    return result.json()


def snapshot(database, purchase):
    with database.connect() as db:
        return db.execute(
            text(
                """SELECT seats,status FROM events JOIN bookings ON events.id=event_id WHERE bookings.id=:id"""
            ),
            purchase,
        ).one()


def test_only_owner_can_cancel(client, identity, purchase, database):
    response = client.post(f"/api/bookings/{purchase['id']}/cancel", headers=identity())
    assert response.status_code == 403
    assert snapshot(database, purchase) == (2, "confirmed")


def test_cancelling_twice_returns_inventory_once(client, customer, purchase, database):
    path = f"/api/bookings/{purchase['id']}/cancel"
    assert client.post(path, headers=customer).status_code == 200
    assert snapshot(database, purchase) == (4, "cancelled")
    assert client.post(path, headers=customer).status_code == 409
    assert snapshot(database, purchase) == (4, "cancelled")


def test_started_booking_remains_confirmed(client, customer, purchase, database):
    with database.begin() as db:
        db.execute(
            text(
                "UPDATE events SET starts_at='2000-01-01T00:00:00Z' WHERE id=:event_id"
            ),
            purchase,
        )
    response = client.post(f"/api/bookings/{purchase['id']}/cancel", headers=customer)
    assert response.status_code == 409
    assert snapshot(database, purchase) == (2, "confirmed")

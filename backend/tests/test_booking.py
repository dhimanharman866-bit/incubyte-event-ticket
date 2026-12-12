from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier

from sqlalchemy import text


def state(database, event_id):
    with database.connect() as db:
        seats = db.scalar(
            text("SELECT seats FROM events WHERE id=:id"), dict(id=event_id)
        )
        rows = (
            db.execute(
                text("SELECT * FROM bookings WHERE event_id=:id"), dict(id=event_id)
            )
            .mappings()
            .all()
        )
        return seats, rows


def test_invalid_counts_leave_inventory_and_bookings_unchanged(
    client, customer, seed, database
):
    event_id = seed()
    for count in [0, -1, 1.5, True, "2", None, 5]:
        result = client.post(
            f"/api/events/{event_id}/book", headers=customer, json={"tickets": count}
        )
        assert result.status_code == (409 if count == 5 else 422)
        assert result.json()["detail"]
        assert state(database, event_id) == (4, [])


def test_past_event_cannot_be_booked(client, customer, seed, database):
    event_id = seed(starts_at="2000-01-01T00:00:00Z")
    result = client.post(
        f"/api/events/{event_id}/book", headers=customer, json={"tickets": 1}
    )
    assert result.status_code == 409
    assert state(database, event_id) == (4, [])


def test_booking_saves_confirmed_price_snapshot(
    client, customer, seed, database, admin, event
):
    event_id = seed()
    result = client.post(
        f"/api/events/{event_id}/book", headers=customer, json={"tickets": 2}
    )
    assert result.status_code == 201
    assert (
        client.put(
            f"/api/events/{event_id}", headers=admin, json={**event, "price": 99}
        ).status_code
        == 200
    )
    assert client.delete(f"/api/events/{event_id}", headers=admin).status_code == 409
    seats, rows = state(database, event_id)
    (booking,) = rows
    assert seats == 2 and booking.tickets == 2
    assert booking.total_price == Decimal("65.00")
    assert booking.status == "confirmed" and booking.booked_at.tzinfo
    assert booking.id == result.json()["id"] and booking.user_id


def test_only_one_simultaneous_request_gets_last_seat(
    client, customer, seed, database, identity
):
    event_id = seed(seats=1)
    barrier = Barrier(2)

    def reserve(headers):
        barrier.wait(timeout=10)
        return client.post(
            f"/api/events/{event_id}/book", headers=headers, json={"tickets": 1}
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(reserve, [customer, identity()])) == [201, 409]
    seats, rows = state(database, event_id)
    assert seats == 0 and len(rows) == 1 and rows[0].tickets == 1

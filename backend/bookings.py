from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from backend.auth import current_user
from backend.database import engine

router = APIRouter()


class TicketRequest(BaseModel):
    tickets: int = Field(strict=True, gt=0)


@router.post("/api/events/{id}/book", status_code=201)
def book(id: int, data: TicketRequest, user=Depends(current_user)):
    with engine.begin() as db:
        event = locked_event(db, id)
        ensure_upcoming(event)
        if event.seats < data.tickets:
            raise HTTPException(409, "Not enough seats available")
        db.execute(
            text("UPDATE events SET seats=seats-:n WHERE id=:id"),
            {"id": id, "n": data.tickets},
        )
        return (
            db.execute(
                text("""INSERT INTO bookings(user_id,event_id,tickets,total_price)
          VALUES(:uid,:id,:n,:total) RETURNING *"""),
                {
                    "uid": user.id,
                    "id": id,
                    "n": data.tickets,
                    "total": event.price * data.tickets,
                },
            )
            .mappings()
            .one()
        )


def locked_event(db, id):
    event = (
        db.execute(text("SELECT * FROM events WHERE id=:id FOR UPDATE"), {"id": id})
        .mappings()
        .first()
    )
    if not event:
        raise HTTPException(404, "Event not found")
    return event


@router.get("/api/bookings/me")
def my_bookings(user=Depends(current_user)):
    return booking_history(user.id)


def booking_history(user_id):
    with engine.connect() as db:
        return (
            db.execute(
                text("""SELECT b.*, e.name,e.category,e.venue,e.starts_at,e.code
        FROM bookings b JOIN events e ON e.id=b.event_id
        WHERE b.user_id=:uid ORDER BY b.booked_at DESC"""),
                {"uid": user_id},
            )
            .mappings()
            .all()
        )


@router.post("/api/bookings/{id}/cancel")
def cancel(id: int, user=Depends(current_user)):
    with engine.begin() as db:
        booking = (
            db.execute(
                text("SELECT * FROM bookings WHERE id=:id FOR UPDATE"), {"id": id}
            )
            .mappings()
            .first()
        )
        if not booking:
            raise HTTPException(404, "Booking not found")
        if booking.user_id != user.id:
            raise HTTPException(403, "Only the owner can cancel")
        if booking.status != "confirmed":
            raise HTTPException(409, "Already cancelled")
        event = locked_event(db, booking.event_id)
        ensure_upcoming(event)
        db.execute(
            text("UPDATE events SET seats=seats+:n WHERE id=:id"),
            {"id": event.id, "n": booking.tickets},
        )
        return (
            db.execute(
                text("UPDATE bookings SET status='cancelled' WHERE id=:id RETURNING *"),
                {"id": id},
            )
            .mappings()
            .one()
        )


def ensure_upcoming(event):
    if event.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(409, "Event has started")

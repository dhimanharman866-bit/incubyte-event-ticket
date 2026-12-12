import os

import bcrypt
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy import create_engine, text

app = FastAPI()
engine = create_engine(os.environ["DATABASE_URL"])


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def valid_length(cls, value):
        if len(value.encode()) > 72:
            raise ValueError("Password exceeds 72 bytes")
        return value


@app.post("/api/auth/register", status_code=201)
def register(data: Credentials):
    hashed = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode()
    with engine.begin() as db:
        user = (
            db.execute(
                text("""
            INSERT INTO users(email,password_hash) VALUES (:email,:hashed)
            ON CONFLICT(email) DO NOTHING RETURNING id,email,is_admin
        """),
                dict(email=data.email.lower(), hashed=hashed),
            )
            .mappings()
            .first()
        )
        if not user:
            raise HTTPException(409, "Email already registered")
        return user


from datetime import datetime, timedelta, timezone

import jwt


@app.post("/api/auth/login")
def login(data: Credentials):
    with engine.connect() as db:
        user = (
            db.execute(
                text("SELECT * FROM users WHERE email=:email"),
                dict(email=data.email.lower()),
            )
            .mappings()
            .first()
        )
    if not user or not bcrypt.checkpw(
        data.password.encode(), user.password_hash.encode()
    ):
        raise HTTPException(401, "Invalid email or password")
    token = issue_token(user.id)
    return dict(access_token=token, token_type="bearer", is_admin=user.is_admin)


def issue_token(user_id):
    return jwt.encode(
        {"sub": str(user_id), "exp": datetime.now(timezone.utc) + timedelta(hours=4)},
        os.environ["JWT_SECRET"],
        algorithm="HS256",
    )


from datetime import date
from decimal import Decimal

from fastapi import Depends
from fastapi.security import HTTPBearer


def decode_user_id(token):
    try:
        claims = jwt.decode(
            token.credentials if token else "",
            os.environ["JWT_SECRET"],
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(401, "Please sign in")


def current_user(token=Depends(HTTPBearer(auto_error=False))):
    uid = decode_user_id(token)
    with engine.connect() as db:
        user = (
            db.execute(
                text("SELECT id,email,is_admin FROM users WHERE id=:id"), dict(id=uid)
            )
            .mappings()
            .first()
        )
    if not user:
        raise HTTPException(401, "Please sign in")
    return user


@app.get("/api/events")
@app.get("/api/events/search")
def events(
    name: str = "",
    venue: str = "",
    category: str = "",
    date_from: date | None = None,
    date_to: date | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    user=Depends(current_user),
):
    filters = ["starts_at > now()"]
    params = {}
    for field, value in dict(name=name, venue=venue, category=category).items():
        if value:
            filters.append(f"{field} ILIKE :{field}")
            params[field] = f"%{value}%"
    for key, value, expression in [
        ("date_from", date_from, "(starts_at AT TIME ZONE 'UTC')::date >= :date_from"),
        ("date_to", date_to, "(starts_at AT TIME ZONE 'UTC')::date <= :date_to"),
        ("min_price", min_price, "price >= :min_price"),
        ("max_price", max_price, "price <= :max_price"),
    ]:
        if value is not None:
            filters.append(expression)
            params[key] = value
    with engine.connect() as db:
        return (
            db.execute(
                text(
                    "SELECT * FROM events WHERE "
                    + " AND ".join(filters)
                    + " ORDER BY starts_at,id"
                ),
                params,
            )
            .mappings()
            .all()
        )


from pydantic import AwareDatetime
from sqlalchemy.exc import IntegrityError


def require_admin(user=Depends(current_user)):
    if not user.is_admin:
        raise HTTPException(403, "Administrator required")
    return user


class EventData(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, str_min_length=1)
    code: str
    name: str
    venue: str
    category: str
    starts_at: AwareDatetime
    price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class NewEvent(EventData):
    seats: int = Field(strict=True, ge=0, le=2147483647)


class ExtraSeats(BaseModel):
    seats: int = Field(strict=True, gt=0, le=2147483647)


def change_event(sql, **params):
    try:
        with engine.begin() as db:
            result = db.execute(text(sql + " RETURNING *"), params).mappings().first()
            if not result:
                raise HTTPException(404, "Event not found")
            return result
    except IntegrityError as error:
        if error.orig.pgcode == "23503":
            raise HTTPException(409, "Events with booking history cannot be deleted")
        if error.orig.pgcode == "23505":
            raise HTTPException(409, "Event code already exists")
        raise


from fastapi import APIRouter

management = APIRouter(dependencies=[Depends(require_admin)])


@management.post("/api/events", status_code=201)
def create_event(data: NewEvent):
    return change_event(
        """INSERT INTO events(code,name,venue,category,starts_at,price,seats)
        VALUES(:code,:name,:venue,:category,:starts_at,:price,:seats)""",
        **data.model_dump(),
    )


@management.put("/api/events/{id}")
def update_event(id: int, data: EventData):
    return change_event(
        """UPDATE events SET code=:code,name=:name,venue=:venue,
        category=:category,starts_at=:starts_at,price=:price WHERE id=:id""",
        id=id,
        **data.model_dump(),
    )


@management.delete("/api/events/{id}", status_code=204)
def delete_event(id: int):
    change_event("DELETE FROM events WHERE id=:id", id=id)


@management.post("/api/events/{id}/add-seats")
def add_seats(id: int, data: ExtraSeats):
    return change_event(
        "UPDATE events SET seats=seats+:seats WHERE id=:id", id=id, seats=data.seats
    )


app.include_router(management)


class TicketRequest(BaseModel):
    tickets: int = Field(strict=True, gt=0)


@app.post("/api/events/{id}/book", status_code=201)
def book(id: int, data: TicketRequest, user=Depends(current_user)):
    with engine.begin() as db:
        event = locked_event(db, id)
        ensure_upcoming(event)
        if event.seats < data.tickets:
            raise HTTPException(409, "Not enough seats available")
        db.execute(
            text("UPDATE events SET seats=seats-:n WHERE id=:id"),
            dict(id=id, n=data.tickets),
        )
        return (
            db.execute(
                text("""INSERT INTO bookings(user_id,event_id,tickets,total_price)
          VALUES(:uid,:id,:n,:total) RETURNING *"""),
                dict(
                    uid=user.id, id=id, n=data.tickets, total=event.price * data.tickets
                ),
            )
            .mappings()
            .one()
        )


def locked_event(db, id):
    event = (
        db.execute(text("SELECT * FROM events WHERE id=:id FOR UPDATE"), dict(id=id))
        .mappings()
        .first()
    )
    if not event:
        raise HTTPException(404, "Event not found")
    return event


@app.get("/api/bookings/me")
def my_bookings(user=Depends(current_user)):
    return booking_history(user.id)


def booking_history(user_id):
    with engine.connect() as db:
        return (
            db.execute(
                text("""SELECT b.*, e.name,e.category,e.venue,e.starts_at,e.code
        FROM bookings b JOIN events e ON e.id=b.event_id
        WHERE b.user_id=:uid ORDER BY b.booked_at DESC"""),
                dict(uid=user_id),
            )
            .mappings()
            .all()
        )


@app.post("/api/bookings/{id}/cancel")
def cancel(id: int, user=Depends(current_user)):
    with engine.begin() as db:
        booking = (
            db.execute(
                text("SELECT * FROM bookings WHERE id=:id FOR UPDATE"), dict(id=id)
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
            dict(id=event.id, n=booking.tickets),
        )
        return (
            db.execute(
                text("UPDATE bookings SET status='cancelled' WHERE id=:id RETURNING *"),
                dict(id=id),
            )
            .mappings()
            .one()
        )


def ensure_upcoming(event):
    if event.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(409, "Event has started")

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

@app.exception_handler(RequestValidationError)
async def validation_error(request,error):
    return JSONResponse(status_code=422,content={"detail":[{"loc":e["loc"],"msg":e["msg"]} for e in error.errors()]})

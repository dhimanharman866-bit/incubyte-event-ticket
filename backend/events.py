from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from backend.auth import current_user, require_admin
from backend.database import engine

router = APIRouter()


@router.get("/api/events")
@router.get("/api/events/search")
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
    for field, value in {"name": name, "venue": venue, "category": category}.items():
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
            raise HTTPException(
                409, "Events with booking history cannot be deleted"
            ) from error
        if error.orig.pgcode == "23505":
            raise HTTPException(409, "Event code already exists") from error
        raise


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


router.include_router(management)

import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text


@pytest.fixture
def registration():
    return {"email": f"maya-{uuid4().hex}@example.com", "password": "Sunrise!9382"}


@pytest.fixture
def database(monkeypatch):
    url = os.environ["TEST_DATABASE_URL"]
    if make_url(url).database != "incubyte_test":
        pytest.fail("Registration tests require the incubyte_test database")
    monkeypatch.setenv("DATABASE_URL", url)
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            assert (
                connection.scalar(text("SELECT current_database()")) == "incubyte_test"
            )
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def client(database):
    from backend.main import app

    with TestClient(app) as client:
        yield client


@pytest.fixture
def identity(client, database):
    def create(admin=False):
        data = {"email": f"{uuid4().hex}@example.com", "password": "Testpass123"}
        user = client.post("/api/auth/register", json=data).json()
        if admin:
            with database.begin() as db:
                db.execute(text("UPDATE users SET is_admin=true WHERE id=:id"), user)
        token = client.post("/api/auth/login", json=data).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return create


@pytest.fixture
def customer(identity):
    return identity()


@pytest.fixture
def admin(identity):
    return identity(True)


@pytest.fixture
def event():
    return {
        "code": uuid4().hex,
        "name": "Night Jazz",
        "venue": "Studio",
        "category": "Concert",
        "starts_at": "2099-04-05T18:00:00Z",
        "price": "32.50",
        "seats": 4,
    }


@pytest.fixture
def seed(database, event):
    def insert(**changes):
        with database.begin() as db:
            return db.scalar(
                text("""INSERT INTO events(code,name,venue,category,starts_at,price,seats)
                VALUES(:code,:name,:venue,:category,:starts_at,:price,:seats) RETURNING id"""),
                {**event, "code": uuid4().hex, **changes},
            )

    return insert

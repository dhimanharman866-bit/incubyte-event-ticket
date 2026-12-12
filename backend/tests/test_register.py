import os
from uuid import uuid4

import bcrypt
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
            assert connection.scalar(text("SELECT current_database()")) == "incubyte_test"
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def client(database):
    from backend.main import app

    with TestClient(app) as client:
        yield client


def users_for(database, email):
    with database.connect() as connection:
        return connection.execute(
            text("SELECT * FROM users WHERE email = :email"), {"email": email}
        ).mappings().all()


def test_valid_registration_creates_a_regular_user(client, database, registration):
    response = client.post("/api/auth/register", json=registration)

    assert response.status_code == 201
    user, = users_for(database, registration["email"])
    assert user["is_admin"] is False


def test_duplicate_email_is_rejected_and_only_one_user_exists(client, database, registration):
    first = client.post("/api/auth/register", json=registration)
    assert first.status_code == 201

    duplicate = client.post("/api/auth/register", json=registration)

    assert duplicate.status_code == 409
    detail = duplicate.json()["detail"].lower()
    assert "email" in detail and "already" in detail
    assert len(users_for(database, registration["email"])) == 1


def test_registration_cannot_grant_admin_privileges(client, database, registration):
    response = client.post("/api/auth/register", json={**registration, "is_admin": True})

    assert response.status_code == 422
    assert users_for(database, registration["email"]) == []


def test_password_is_hashed_and_credentials_are_omitted_from_response(
    client, database, registration
):
    response = client.post("/api/auth/register", json=registration)

    assert response.status_code == 201
    user, = users_for(database, registration["email"])
    password_hash = user["password_hash"]
    assert bcrypt.checkpw(registration["password"].encode(), password_hash.encode())
    assert "password" not in response.text.lower()
    assert registration["password"] not in response.text
    assert password_hash not in response.text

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

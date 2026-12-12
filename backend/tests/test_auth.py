from sqlalchemy import text


def test_login_returns_a_token_and_regular_role(client, registration):
    client.post("/api/auth/register", json=registration)
    response = client.post("/api/auth/login", json=registration)
    assert response.status_code == 200
    assert response.json()["access_token"]
    assert response.json()["is_admin"] is False
    assert "password" not in response.text


def test_wrong_password_is_rejected(client, registration):
    client.post("/api/auth/register", json=registration)
    assert (
        client.post(
            "/api/auth/login", json={**registration, "password": "wrongpass"}
        ).status_code
        == 401
    )


def test_login_reads_admin_role_from_database(client, registration, database):
    client.post("/api/auth/register", json=registration)
    with database.begin() as db:
        db.execute(
            text("UPDATE users SET is_admin=true WHERE email=:email"), registration
        )
    assert (
        client.post("/api/auth/login", json=registration).json().get("is_admin") is True
    )

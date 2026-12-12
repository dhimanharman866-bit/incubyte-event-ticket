import pytest


@pytest.mark.parametrize("path", ["/api/events", "/api/events/search"])
def test_events_require_valid_token(client, path):
    assert client.get(path).status_code == 401
    assert (
        client.get(path, headers={"Authorization": "Bearer invalid"}).status_code == 401
    )


def test_only_upcoming_events_are_listed(client, customer, seed):
    future = seed()
    past = seed(starts_at="2000-01-01T00:00:00Z")
    response = client.get("/api/events", headers=customer)
    assert response.status_code == 200
    ids = {e["id"] for e in response.json()}
    assert future in ids and past not in ids


def test_each_search_filter_includes_and_excludes_correctly(client, customer, seed):
    match = seed()
    other = seed(
        name="Opera",
        venue="Park",
        category="Theatre",
        price="45",
        starts_at="2099-06-01T18:00:00Z",
    )
    for query in [
        dict(name="jAz"),
        dict(venue="tud"),
        dict(category="concert"),
        dict(date_to="2099-04-05"),
        dict(max_price="32.50"),
        dict(date_from="2099-06-01"),
        dict(min_price=45),
    ]:
        response = client.get("/api/events/search", headers=customer, params=query)
        assert response.status_code == 200
        ids = {e["id"] for e in response.json()}
        expected = {other} if "date_from" in query or "min_price" in query else {match}
        assert ids & {match, other} == expected, query

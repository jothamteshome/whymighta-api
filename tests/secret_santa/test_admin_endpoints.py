import pytest

BASE = "/v1/secret-santa"
ADMIN = f"{BASE}/admin"
PASSWORD = "correct horse battery staple"


@pytest.fixture
def admin_headers(client):
    return {"X-Admin-Key": client.app.state.secret_santa.config.ADMIN_KEY.get_secret_value()}


def signup(client, name="Rudolph"):
    body = {"joinCode": "test-join-code", "name": name, "password": PASSWORD, "address": "North Pole"}
    assert client.post(f"{BASE}/signup", json=body).status_code == 204


def id_of(client, admin_headers, name="Rudolph"):
    participants = client.get(f"{ADMIN}/participants", headers=admin_headers).json()
    return next(p["id"] for p in participants if p["name"] == name)


# ------------- Admin key -------------
@pytest.mark.parametrize("headers", [{}, {"X-Admin-Key": "wrong"}, {"X-Admin-Key": "ñ".encode()}])
def test_missing_wrong_or_odd_key_is_401(client, headers):
    assert client.get(f"{ADMIN}/participants", headers=headers).status_code == 401


@pytest.mark.parametrize("method, path", [
    ("GET", "/participants"),
    ("DELETE", "/participants/some-id"),
    ("POST", "/participants/some-id/reset-password"),
    ("PUT", "/event"),
])
def test_every_admin_route_needs_the_key(client, method, path):
    response = client.request(method, f"{ADMIN}{path}", headers={"X-Admin-Key": "wrong"})

    assert response.status_code == 401


# ------------- List -------------
def test_list_shows_ids_and_names_but_never_addresses(client, admin_headers):
    signup(client, "Rudolph")
    signup(client, "Comet")

    response = client.get(f"{ADMIN}/participants", headers=admin_headers)

    assert response.status_code == 200
    assert sorted(p["name"] for p in response.json()) == ["Comet", "Rudolph"]
    assert all(set(p) == {"id", "name"} for p in response.json())


# ------------- Remove -------------
def test_remove_takes_them_off_the_list_and_logs_them_out(client, admin_headers):
    signup(client)

    response = client.delete(f"{ADMIN}/participants/{id_of(client, admin_headers)}", headers=admin_headers)

    assert response.status_code == 204
    assert client.get(f"{ADMIN}/participants", headers=admin_headers).json() == []
    assert client.get(f"{BASE}/me").status_code == 401


def test_remove_unknown_id_is_404(client, admin_headers):
    assert client.delete(f"{ADMIN}/participants/missing", headers=admin_headers).status_code == 404


def test_remove_after_draw_is_409(client, admin_headers):
    signup(client)
    participant_id = id_of(client, admin_headers)
    with client.app.state.secret_santa._mutate() as state:
        state.assignments = {}

    assert client.delete(f"{ADMIN}/participants/{participant_id}", headers=admin_headers).status_code == 409


# ------------- Reset password -------------
def test_reset_password_gives_a_working_temporary_password(client, admin_headers):
    signup(client)

    response = client.post(f"{ADMIN}/participants/{id_of(client, admin_headers)}/reset-password", headers=admin_headers)

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    temporary = response.json()["temporaryPassword"]
    assert client.get(f"{BASE}/me").status_code == 401
    assert client.post(f"{BASE}/login", json={"name": "Rudolph", "password": temporary}).status_code == 204


def test_reset_password_unknown_id_is_404(client, admin_headers):
    response = client.post(f"{ADMIN}/participants/missing/reset-password", headers=admin_headers)

    assert response.status_code == 404


# ------------- Event -------------
def test_update_event_shows_in_the_public_event(client, admin_headers):
    response = client.put(f"{ADMIN}/event", json={"budget": 25, "shipBy": "2026-12-15"}, headers=admin_headers)

    assert response.status_code == 204
    event = client.get(f"{BASE}/event").json()
    assert event["budget"] == 25
    assert event["shipBy"] == "2026-12-15"


@pytest.mark.parametrize("body", [
    {"budget": 25},
    {"budget": -1, "shipBy": None},
    {"budget": 100_001, "shipBy": None},
    {"budget": 25, "shipBy": "not-a-date"},
])
def test_update_event_refuses_bad_bodies(client, admin_headers, body):
    assert client.put(f"{ADMIN}/event", json=body, headers=admin_headers).status_code == 422
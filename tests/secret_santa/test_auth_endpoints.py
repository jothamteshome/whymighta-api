import pytest
from fastapi.testclient import TestClient
from server.main import create_app

BASE = "/v1/secret-santa"
PASSWORD = "correct horse battery staple"
WRONG = "not the right password at all"


def signup(client, **overrides):
    body = {"joinCode": "test-join-code", "name": "Rudolph", "password": PASSWORD, "address": "North Pole"}
    return client.post(f"{BASE}/signup", json={**body, **overrides})


def login(client, name="Rudolph", password=PASSWORD):
    return client.post(f"{BASE}/login", json={"name": name, "password": password})


def cookie_flags(response):
    return [part.strip() for part in response.headers["set-cookie"].split(";")[1:]]


# ------------- Signup -------------
def test_signup_logs_you_in(client):
    assert signup(client).status_code == 204

    response = client.get(f"{BASE}/me")

    assert response.status_code == 200
    assert response.json() == {"name": "Rudolph", "address": "North Pole", "recipient": None}
    assert response.headers["cache-control"] == "no-store"


def test_session_cookie_flags(client):
    flags = cookie_flags(signup(client))

    assert "HttpOnly" in flags
    assert "Secure" in flags
    assert "SameSite=strict" in flags
    assert "Path=/v1/secret-santa" in flags
    assert "Max-Age=604800" in flags


def test_cookie_is_not_secure_in_development(monkeypatch):
    monkeypatch.setenv("ENV", "development")
    client = TestClient(create_app())

    assert "Secure" not in cookie_flags(signup(client))


def test_wrong_join_code_is_403_without_a_cookie(client):
    response = signup(client, joinCode="wrong-code")

    assert response.status_code == 403
    assert "set-cookie" not in response.headers


def test_taken_name_is_409(client):
    signup(client)

    response = signup(client, name="RUDOLPH")

    assert response.status_code == 409
    assert response.json()["detail"] == "That name is taken"


def test_signup_after_draw_is_409(client):
    with client.app.state.secret_santa._mutate() as state:
        state.assignments = {}

    response = signup(client)

    assert response.status_code == 409
    assert response.json()["detail"] == "Signup is closed"


@pytest.mark.parametrize("overrides", [
    {"name": ""},
    {"name": "   "},
    {"name": "x" * 41},
    {"password": "x" * 14},
    {"password": "x" * 129},
    {"address": ""},
    {"address": "x" * 501},
])
def test_signup_refuses_out_of_range_fields(client, overrides):
    assert signup(client, **overrides).status_code == 422


@pytest.mark.parametrize("overrides", [
    {"name": "x" * 40},
    {"password": "x" * 15},
    {"password": "x" * 128},
    {"address": "x" * 500},
])
def test_signup_accepts_fields_at_the_limits(client, overrides):
    assert signup(client, **overrides).status_code == 204


# ------------- Login -------------
def test_login_sets_a_working_cookie(client):
    signup(client)
    client.cookies.clear()

    assert login(client, name="rudolph").status_code == 204
    assert client.get(f"{BASE}/me").status_code == 200


def test_wrong_password_and_unknown_name_look_the_same(client):
    signup(client)

    wrong_password = login(client, password=WRONG)
    unknown_name = login(client, name="Nobody")

    assert wrong_password.status_code == unknown_name.status_code == 401
    assert wrong_password.json() == unknown_name.json()


def test_lockout_is_429(client):
    signup(client)
    for _ in range(5):
        login(client, password=WRONG)

    assert login(client).status_code == 429


# ------------- Session -------------
def test_me_without_a_cookie_is_401(client):
    assert client.get(f"{BASE}/me").status_code == 401


def test_me_with_a_made_up_cookie_is_401(client):
    response = client.get(f"{BASE}/me", headers={"Cookie": "ss_session=made-up-token"})

    assert response.status_code == 401


def test_logout_ends_the_session_on_the_server(client):
    signup(client)
    token = client.cookies.get("ss_session")

    response = client.post(f"{BASE}/logout")

    assert response.status_code == 204
    assert client.get(f"{BASE}/me", headers={"Cookie": f"ss_session={token}"}).status_code == 401


def test_logout_without_a_cookie_is_fine(client):
    assert client.post(f"{BASE}/logout").status_code == 204


# ------------- CSRF guard -------------
def test_text_plain_body_is_refused(client):
    signup(client)

    response = client.post(
        f"{BASE}/login",
        content=f'{{"name": "Rudolph", "password": "{PASSWORD}"}}',
        headers={"Content-Type": "text/plain"},
    )

    assert response.status_code == 422


def test_body_without_content_type_is_refused(client):
    signup(client)

    response = client.post(f"{BASE}/login", content=f'{{"name": "Rudolph", "password": "{PASSWORD}"}}')

    assert response.status_code == 422


# ------------- Address -------------
def test_update_address_returns_and_keeps_the_new_address(client):
    signup(client)

    response = client.put(f"{BASE}/me/address", json={"address": "  South Pole  "})

    assert response.status_code == 200
    assert response.json() == {"name": "Rudolph", "address": "South Pole", "recipient": None}
    assert client.get(f"{BASE}/me").json()["address"] == "South Pole"


@pytest.mark.parametrize("address", ["", "   ", "x" * 501])
def test_update_address_refuses_out_of_range_values(client, address):
    signup(client)

    assert client.put(f"{BASE}/me/address", json={"address": address}).status_code == 422


def test_update_address_needs_a_login(client):
    assert client.put(f"{BASE}/me/address", json={"address": "South Pole"}).status_code == 401


def test_update_address_after_removal_is_401(client):
    signup(client)
    with client.app.state.secret_santa._mutate() as state:
        state.participants.clear()

    assert client.put(f"{BASE}/me/address", json={"address": "South Pole"}).status_code == 401
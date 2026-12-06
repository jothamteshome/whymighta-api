import pytest
from fastapi.testclient import TestClient

BASE = "/v1/secret-santa"
ADMIN = f"{BASE}/admin"
PASSWORD = "correct horse battery staple"


@pytest.fixture
def admin_headers(client):
    return {"X-Admin-Key": client.app.state.secret_santa.config.ADMIN_KEY.get_secret_value()}


def signed_up(client, name):
    # Each person gets their own client, so each keeps their own cookie
    person = TestClient(client.app, base_url="https://testserver")
    body = {"joinCode": "test-join-code", "name": name, "password": PASSWORD, "address": f"{name}'s house"}
    assert person.post(f"{BASE}/signup", json=body).status_code == 204
    return person


def test_draw_routes_need_the_admin_key(client):
    assert client.post(f"{ADMIN}/draw").status_code == 401
    assert client.delete(f"{ADMIN}/draw").status_code == 401


def test_draw_with_fewer_than_three_is_409(client, admin_headers):
    signed_up(client, "Rudolph")
    signed_up(client, "Comet")

    assert client.post(f"{ADMIN}/draw", headers=admin_headers).status_code == 409


def test_everyone_sees_someone_else_after_the_draw(client, admin_headers):
    people = {name: signed_up(client, name) for name in ["Rudolph", "Comet", "Vixen", "Dasher"]}
    assert people["Rudolph"].get(f"{BASE}/me").json()["recipient"] is None

    assert client.post(f"{ADMIN}/draw", headers=admin_headers).status_code == 204

    recipients = {name: person.get(f"{BASE}/me").json()["recipient"] for name, person in people.items()}
    assert sorted(r["name"] for r in recipients.values()) == sorted(people)
    assert all(recipients[name]["name"] != name for name in people)
    assert all(set(r) == {"name", "address"} for r in recipients.values())
    assert all(r["address"] == f"{r['name']}'s house" for r in recipients.values())


def test_second_draw_is_409(client, admin_headers):
    for name in ["Rudolph", "Comet", "Vixen"]:
        signed_up(client, name)
    assert client.post(f"{ADMIN}/draw", headers=admin_headers).status_code == 204

    assert client.post(f"{ADMIN}/draw", headers=admin_headers).status_code == 409


def test_reset_hides_recipients_and_allows_a_redraw(client, admin_headers):
    people = [signed_up(client, name) for name in ["Rudolph", "Comet", "Vixen"]]
    client.post(f"{ADMIN}/draw", headers=admin_headers)

    assert client.delete(f"{ADMIN}/draw", headers=admin_headers).status_code == 204

    assert people[0].get(f"{BASE}/me").json()["recipient"] is None
    assert client.post(f"{ADMIN}/draw", headers=admin_headers).status_code == 204


def test_changing_your_address_after_the_draw_keeps_your_recipient(client, admin_headers):
    rudolph = signed_up(client, "Rudolph")
    signed_up(client, "Comet")
    signed_up(client, "Vixen")
    client.post(f"{ADMIN}/draw", headers=admin_headers)

    response = rudolph.put(f"{BASE}/me/address", json={"address": "Rudolph's new house"})

    assert response.status_code == 200
    assert response.json()["recipient"] is not None
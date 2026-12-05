from apps.secret_santa.models.participant import Participant
from datetime import date

def add_participant(service, participant_id: str, name: str) -> None:
    # TODO: Replace with signup endpoint once it exists
    with service._mutate() as state:
        state.participants[participant_id] = Participant(
            id=participant_id, name=name, password_hash="not-a-real-hash", address="North Pole"
        )


def test_event_starts_empty_with_signup_open(client):
    response = client.get("/v1/secret-santa/event")

    assert response.status_code == 200
    assert response.json() == {
        "budget": None,
        "shipBy": None,
        "signupOpen": True,
        "participantCount": 0,
    }
    assert response.headers["cache-control"] == "no-store"


def test_event_shows_settings_and_counts_participants(client):
    service = client.app.state.secret_santa
    with service._mutate() as state:
        state.event.budget = 25
        state.event.ship_by = date(2026, 12, 15)
    add_participant(service, "p1", "Rudolph")
    add_participant(service, "p2", "Comet")

    response = client.get("/v1/secret-santa/event")

    assert response.json() == {
        "budget": 25,
        "shipBy": "2026-12-15",
        "signupOpen": True,
        "participantCount": 2,
    }


def test_signup_closes_once_assignments_exist(client):
    service = client.app.state.secret_santa
    with service._mutate() as state:
        state.assignments = {"p1": "p2"}

    response = client.get("/v1/secret-santa/event")

    assert response.json()["signupOpen"] is False
import pytest
from apps.secret_santa import errors, models
from apps.secret_santa.service import SecretSantaService


def add_people(service, count):
    with service._mutate() as state:
        for i in range(count):
            state.participants[f"p{i}"] = models.Participant(
                id=f"p{i}", name=f"Person {i}", password_hash="not-a-real-hash", address=f"{i} Candy Cane Lane"
            )


# ------------- Draw -------------
@pytest.mark.parametrize("count", range(3, 9))
def test_draw_makes_one_loop_through_everyone(tmp_path, count):
    service = SecretSantaService(data_dir=tmp_path)
    add_people(service, count)

    service.draw()

    assignments = service.state.assignments
    assert len(assignments) == count
    assert all(giver != recipient for giver, recipient in assignments.items())
    # Follow the chain from p0: it should visit everyone once and come back to p0
    visited, current = [], "p0"
    while current not in visited:
        visited.append(current)
        current = assignments[current]
    assert len(visited) == count
    assert current == "p0"


@pytest.mark.parametrize("count", [0, 1, 2])
def test_draw_needs_three_people(tmp_path, count):
    service = SecretSantaService(data_dir=tmp_path)
    add_people(service, count)

    with pytest.raises(errors.NotEnoughParticipantsError):
        service.draw()

    assert service.state.assignments is None


def test_second_draw_is_refused_and_keeps_the_first(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    add_people(service, 4)
    service.draw()
    first = dict(service.state.assignments)

    with pytest.raises(errors.AlreadyDrawnError):
        service.draw()

    assert service.state.assignments == first


def test_draw_survives_restart(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    add_people(service, 3)
    service.draw()

    assert SecretSantaService(data_dir=tmp_path).state.assignments == service.state.assignments


# ------------- Recipient -------------
def test_me_shows_the_recipient_only_after_the_draw(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    add_people(service, 3)
    assert service.me(participant_id="p0").recipient is None

    service.draw()

    expected = service.state.participants[service.state.assignments["p0"]]
    recipient = service.me(participant_id="p0").recipient
    assert (recipient.name, recipient.address) == (expected.name, expected.address)


def test_recipient_address_is_always_current(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    add_people(service, 3)
    service.draw()

    service.update_address(participant_id=service.state.assignments["p0"], address="1 New Street")

    assert service.me(participant_id="p0").recipient.address == "1 New Street"


def test_changing_your_address_still_returns_your_recipient(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    add_people(service, 3)
    service.draw()

    info = service.update_address(participant_id="p0", address="1 New Street")

    assert info.recipient is not None


# ------------- Reset -------------
def test_reset_clears_the_draw_and_allows_a_new_one(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    add_people(service, 3)
    service.draw()

    service.reset_draw()

    assert service.state.assignments is None
    assert service.me(participant_id="p0").recipient is None
    service.draw()
    assert len(service.state.assignments) == 3
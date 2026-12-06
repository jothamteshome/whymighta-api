import pytest
from apps.secret_santa import errors
from apps.secret_santa.service import SecretSantaService
from datetime import date

PASSWORD = "correct horse battery staple"


def signup(service, name="Rudolph"):
    join_code = service.config.JOIN_CODE.get_secret_value()
    return service.signup(join_code=join_code, name=name, password=PASSWORD, address="North Pole")


# ------------- List -------------
def test_list_has_ids_and_names_only(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    signup(service, name="Rudolph")
    signup(service, name="Comet")

    summaries = service.list_participants()

    assert sorted(s.name for s in summaries) == ["Comet", "Rudolph"]
    assert all(set(s.model_dump()) == {"id", "name"} for s in summaries)


# ------------- Remove -------------
def test_remove_ends_only_that_persons_sessions(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    rudolph = signup(service, name="Rudolph")
    comet = signup(service, name="Comet")

    service.remove_participant(participant_id=service.participant_for_token(token=rudolph))

    assert service.participant_for_token(token=rudolph) is None
    assert service.participant_for_token(token=comet) is not None


def test_remove_survives_restart(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    participant_id = service.participant_for_token(token=signup(service))

    service.remove_participant(participant_id=participant_id)

    assert SecretSantaService(data_dir=tmp_path).state.participants == {}


def test_remove_unknown_id_raises(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)

    with pytest.raises(errors.ParticipantNotFoundError):
        service.remove_participant(participant_id="missing")


def test_remove_after_draw_raises_and_keeps_the_person(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    participant_id = service.participant_for_token(token=signup(service))
    with service._mutate() as state:
        state.assignments = {}

    with pytest.raises(errors.AlreadyDrawnError):
        service.remove_participant(participant_id=participant_id)

    assert participant_id in service.state.participants


# ------------- Reset password -------------
def test_reset_password_replaces_the_old_password(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    participant_id = service.participant_for_token(token=signup(service))

    temporary = service.reset_password(participant_id=participant_id)

    assert 15 <= len(temporary) <= 128
    with pytest.raises(errors.InvalidCredentialError):
        service.login(name="Rudolph", password=PASSWORD)
    assert service.login(name="Rudolph", password=temporary)


def test_reset_password_ends_only_that_persons_sessions(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    rudolph = signup(service, name="Rudolph")
    comet = signup(service, name="Comet")

    service.reset_password(participant_id=service.participant_for_token(token=rudolph))

    assert service.participant_for_token(token=rudolph) is None
    assert service.participant_for_token(token=comet) is not None


def test_reset_password_lifts_a_lockout(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    participant_id = service.participant_for_token(token=signup(service))
    for _ in range(5):
        with pytest.raises(errors.InvalidCredentialError):
            service.login(name="Rudolph", password="the password I forgot")

    temporary = service.reset_password(participant_id=participant_id)

    assert service.login(name="Rudolph", password=temporary)


def test_reset_password_unknown_id_raises(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)

    with pytest.raises(errors.ParticipantNotFoundError):
        service.reset_password(participant_id="missing")


# ------------- Event -------------
def test_set_event_shows_in_summary_and_survives_restart(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)

    service.set_event(budget=25, ship_by=date(2026, 12, 15))

    settings = SecretSantaService(data_dir=tmp_path).event_summary().settings
    assert settings.budget == 25
    assert settings.ship_by == date(2026, 12, 15)


def test_set_event_can_clear_values(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    service.set_event(budget=25, ship_by=date(2026, 12, 15))

    service.set_event(budget=None, ship_by=None)

    settings = service.event_summary().settings
    assert settings.budget is None
    assert settings.ship_by is None
import pytest
from apps.secret_santa import errors
from apps.secret_santa.service import SecretSantaService
from datetime import datetime, timedelta, timezone

PASSWORD = "correct horse battery staple"
WRONG = "not the right password at all"

def signup(service, name="Rudolph", password=PASSWORD, address="North Pole"):
    join_code = service.config.JOIN_CODE.get_secret_value()
    return service.signup(join_code=join_code, name=name, password=password, address=address)

def fail_login(service, name, times):
    for _ in range(times):
        with pytest.raises(errors.InvalidCredentialError):
            service.login(name=name, password=WRONG)

# ------------- Signup -------------
def test_signup_returns_a_working_session(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    token = signup(service)
    participant_id = service.participant_for_token(token=token)
    assert service.me(participant_id=participant_id).name == "Rudolph"

def test_wrong_join_code_adds_nobody(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    with pytest.raises(errors.InvalidJoinCodeError):
        service.signup(join_code="wrong-code", name="Rudolph", password=PASSWORD, address="North Pole")
    assert service.state.participants == {}

def test_non_ascii_join_code_is_refused_not_crashed(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    with pytest.raises(errors.InvalidJoinCodeError):
        service.signup(join_code="çødé", name="Rudolph", password=PASSWORD, address="North Pole")

def test_taken_name_ignores_case(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    signup(service, name="Rudolph")
    with pytest.raises(errors.NameTakenError):
        signup(service, name="RUDOLPH")

def test_signup_closed_after_draw(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    with service._mutate() as state:
        state.assignments = {}
    with pytest.raises(errors.SignupClosedError):
        signup(service)

def test_restart_keeps_participants_but_not_sessions(tmp_path):
    token = signup(SecretSantaService(data_dir=tmp_path))
    restarted = SecretSantaService(data_dir=tmp_path)
    assert restarted.participant_for_token(token=token) is None
    assert restarted.login(name="Rudolph", password=PASSWORD)

# ------------- Login -------------
def test_login_ignores_name_case(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    signup(service, name="Rudolph")
    token = service.login(name="rUDOLPH", password=PASSWORD)
    assert service.participant_for_token(token=token) is not None

def test_wrong_password_and_unknown_name_get_the_same_error(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    signup(service)
    with pytest.raises(errors.InvalidCredentialError):
        service.login(name="Rudolph", password=WRONG)
    with pytest.raises(errors.InvalidCredentialError):
        service.login(name="Nobody", password=PASSWORD)

def test_five_failures_lock_the_name(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    signup(service)
    fail_login(service, "Rudolph", 5)
    with pytest.raises(errors.LockedOutError):
        service.login(name="Rudolph", password=PASSWORD)

def test_unknown_names_lock_too(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    fail_login(service, "Nobody", 5)
    with pytest.raises(errors.LockedOutError):
        service.login(name="Nobody", password=PASSWORD)

def test_lock_expires_and_can_lock_again(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    signup(service)
    fail_login(service, "Rudolph", 5)
    service.login_attempts["rudolph"] = (0, datetime.now(timezone.utc) - timedelta(seconds=1))
    service.login(name="Rudolph", password=PASSWORD)
    fail_login(service, "Rudolph", 5)
    with pytest.raises(errors.LockedOutError):
        service.login(name="Rudolph", password=PASSWORD)

def test_success_resets_the_failure_count(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    signup(service)
    fail_login(service, "Rudolph", 4)
    service.login(name="Rudolph", password=PASSWORD)
    fail_login(service, "Rudolph", 4)
    service.login(name="Rudolph", password=PASSWORD)

# ------------- Sessions -------------
def test_raw_token_is_never_stored(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    token = signup(service)
    assert token not in service.sessions

def test_logout_ends_the_session(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    token = signup(service)
    service.logout(token=token)
    service.logout(token=token)
    assert service.participant_for_token(token=token) is None

def test_expired_session_is_refused(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    token = signup(service)
    for session in service.sessions.values():
        session.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    assert service.participant_for_token(token=token) is None

# ------------- Me -------------
def test_me_never_includes_the_password_hash(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    token = signup(service)
    me = service.me(participant_id=service.participant_for_token(token=token))
    assert "password_hash" not in me.model_dump()

def test_me_for_a_missing_participant_is_none(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    assert service.me(participant_id="missing") is None


# ------------- Address -------------
def test_address_change_survives_restart(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)
    participant_id = service.participant_for_token(token=signup(service))

    service.update_address(participant_id=participant_id, address="South Pole")

    restarted = SecretSantaService(data_dir=tmp_path)
    assert restarted.me(participant_id=participant_id).address == "South Pole"


def test_address_change_for_a_missing_participant_raises(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)

    with pytest.raises(errors.ParticipantNotFoundError):
        service.update_address(participant_id="missing", address="South Pole")
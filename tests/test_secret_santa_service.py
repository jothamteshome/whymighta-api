import pytest
from apps.secret_santa.models.participant import Participant
from apps.secret_santa.service import SecretSantaService
from cryptography.fernet import Fernet, InvalidToken
from pydantic import ValidationError

def add_participant(service, participant_id="p1", name="Rudolph", address="North Pole"):
    with service._mutate() as state:
        state.participants[participant_id] = Participant(
            id=participant_id, name=name, password_hash="not-a-real-hash", address=address
        )

# ------------- Persistence -------------
def test_state_survives_restart(tmp_path):
    add_participant(SecretSantaService(data_dir=tmp_path))

    restarted = SecretSantaService(data_dir=tmp_path)

    assert restarted.state.participants["p1"].name == "Rudolph"


def test_state_file_is_encrypted_at_expected_path(tmp_path):
    add_participant(SecretSantaService(data_dir=tmp_path), name="Rudolph", address="North Pole")

    raw = (tmp_path / "secret-santa" / "state.enc").read_bytes()
    assert b"Rudolph" not in raw
    assert b"North Pole" not in raw


def test_wrong_state_key_fails_at_startup(monkeypatch, tmp_path):
    add_participant(SecretSantaService(data_dir=tmp_path))
    monkeypatch.setenv("SECRET_SANTA_STATE_KEY", Fernet.generate_key().decode())

    with pytest.raises(InvalidToken):
        SecretSantaService(data_dir=tmp_path)


def test_raising_inside_mutate_skips_the_save(tmp_path):
    service = SecretSantaService(data_dir=tmp_path)

    with pytest.raises(ValueError):
        with service._mutate():
            raise ValueError("check failed")

    assert not (tmp_path / "secret-santa" / "state.enc").exists()


# ------------- Config -------------
def test_short_admin_key_is_refused(monkeypatch, tmp_path):
    monkeypatch.setenv("SECRET_SANTA_ADMIN_KEY", "too-short")

    with pytest.raises(ValidationError):
        SecretSantaService(data_dir=tmp_path)


def test_empty_join_code_is_refused(monkeypatch, tmp_path):
    monkeypatch.setenv("SECRET_SANTA_JOIN_CODE", "")

    with pytest.raises(ValidationError):
        SecretSantaService(data_dir=tmp_path)
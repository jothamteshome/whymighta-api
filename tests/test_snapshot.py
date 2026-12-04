import pytest
import sys
from cryptography.fernet import Fernet, InvalidToken
from utils.snapshot import EncryptedSnapshot

def new_key() -> str:
    return Fernet.generate_key().decode()

def make_snapshot(tmp_path, key=None):
    return EncryptedSnapshot(path=tmp_path / "state.enc", key=key or new_key())


# ------------- Round trip -------------
def test_save_then_load_returns_same_data(tmp_path):
    snapshot = make_snapshot(tmp_path)
    data = {"name": "Rudolph", "address": "Straße 1, Köln", "count": 3, "tags": ["a", "b"]}

    snapshot.save(data=data)

    assert snapshot.load() == data


def test_load_returns_none_when_nothing_saved(tmp_path):
    snapshot = make_snapshot(tmp_path)

    assert snapshot.load() is None


def test_second_save_replaces_first(tmp_path):
    snapshot = make_snapshot(tmp_path)

    snapshot.save(data={"version": 1})
    snapshot.save(data={"version": 2})

    assert snapshot.load() == {"version": 2}


def test_new_instance_with_same_key_reads_saved_data(tmp_path):
    key = new_key()
    make_snapshot(tmp_path, key).save(data={"name": "Rudolph"})

    assert make_snapshot(tmp_path, key).load() == {"name": "Rudolph"}


# ------------- Encryption -------------
def test_file_on_disk_is_not_plaintext(tmp_path):
    snapshot = make_snapshot(tmp_path)

    snapshot.save(data={"name": "Rudolph", "address": "North Pole"})

    raw = (tmp_path / "state.enc").read_bytes()
    assert b"Rudolph" not in raw
    assert b"North Pole" not in raw


def test_wrong_key_raises(tmp_path):
    make_snapshot(tmp_path).save(data={"name": "Rudolph"})
    other_key_snapshot = make_snapshot(tmp_path)

    with pytest.raises(InvalidToken):
        other_key_snapshot.load()


def test_tampered_file_raises(tmp_path):
    snapshot = make_snapshot(tmp_path)
    snapshot.save(data={"name": "Rudolph"})

    path = tmp_path / "state.enc"
    raw = path.read_bytes()
    i = len(raw) // 2
    replacement = b"A" if raw[i:i + 1] != b"A" else b"B"
    path.write_bytes(raw[:i] + replacement + raw[i + 1:])

    with pytest.raises(InvalidToken):
        snapshot.load()


# ------------- Files on disk -------------
def test_save_creates_missing_folders(tmp_path):
    snapshot = EncryptedSnapshot(path=tmp_path / "secret-santa" / "state.enc", key=new_key())

    snapshot.save(data={"name": "Rudolph"})

    assert (tmp_path / "secret-santa" / "state.enc").exists()


def test_save_leaves_no_temp_files(tmp_path):
    snapshot = make_snapshot(tmp_path)

    snapshot.save(data={"name": "Rudolph"})
    snapshot.save(data={"name": "Comet"})

    assert [p.name for p in tmp_path.iterdir()] == ["state.enc"]


def test_path_that_is_a_folder_is_rejected(tmp_path):
    with pytest.raises(IsADirectoryError):
        EncryptedSnapshot(path=tmp_path, key=new_key())


@pytest.mark.skipif(sys.platform == "win32", reason="Windows doesn't use Unix file permissions")
def test_saved_file_is_owner_only(tmp_path):
    snapshot = make_snapshot(tmp_path)

    snapshot.save(data={"name": "Rudolph"})

    mode = (tmp_path / "state.enc").stat().st_mode & 0o777
    assert mode == 0o600
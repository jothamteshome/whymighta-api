from argon2 import PasswordHasher
from utils import security

def test_hash_roundtrip_works():
    password = "cafe-mittens-sledding"
    hash = security.hash_password(password=password)

    assert security.verify_password(hash=hash, password=password)


def test_wrong_password_returns_false():
    password = "cafe-mittens-sledding"
    wrong_password = "teashop-gloves-sliding"
    hash = security.hash_password(password=password)

    assert not security.verify_password(hash=hash, password=wrong_password)


def test_same_password_hashes_differently_every_time():
    password = "cafe-mittens-sledding"
    hash1 = security.hash_password(password=password)
    hash2 = security.hash_password(password=password)

    assert hash1 != hash2


def test_hash_begins_with_argon2id():
    password = "cafe-mittens-sledding"
    hash = security.hash_password(password=password)

    assert hash.startswith("$argon2id$")


def test_needs_rehash_false_on_fresh_hash():
    password = "cafe-mittens-sledding"
    hash = security.hash_password(password=password)

    assert not security.needs_rehash(hash=hash)


def test_needs_rehash_true_on_hash_made_by_different_password_hasher_settings(monkeypatch):
    password = "cafe-mittens-sledding"
    hash = security.hash_password(password=password)

    monkeypatch.setattr(security, "ph", PasswordHasher(time_cost=1, memory_cost=47104, parallelism=1))

    assert security.needs_rehash(hash=hash)


def test_visually_identical_passwords_match_after_normalization():
    composed = "caf\u00e9-mittens-sledding"
    decomposed = "cafe\u0301-mittens-sledding"
    assert composed != decomposed

    hash = security.hash_password(password=composed)

    assert security.verify_password(hash=hash, password=decomposed)


def test_new_token():
    token1 = security.new_token()
    token2 = security.new_token()

    assert token1 != token2


def test_hash_token():
    token = security.new_token()

    hash1 = security.hash_token(token=token)
    hash2 = security.hash_token(token=token)

    assert hash1 != token
    assert len(hash1) == 64
    assert hash1 == hash2


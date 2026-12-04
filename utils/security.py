import argon2
import hashlib
import secrets
import threading
import unicodedata

ph = argon2.PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
semaphore = threading.BoundedSemaphore(value=2)

def hash_password(*, password: str) -> str:
    with semaphore:
        normalized_password = unicodedata.normalize("NFC", password)
        return ph.hash(normalized_password)


def verify_password(*, hash: str, password: str) -> bool:
    with semaphore:
        try:
            normalized_password = unicodedata.normalize("NFC", password)
            ph.verify(hash, normalized_password)
            return True
        except argon2.exceptions.VerifyMismatchError:
            return False


def needs_rehash(*, hash: str) -> bool:
    return ph.check_needs_rehash(hash)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(*, token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
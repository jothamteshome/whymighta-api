import json
from cryptography.fernet import Fernet
from pathlib import Path
from utils.file import write_file_bytes

class EncryptedSnapshot:
    def __init__(self, *, path: Path, key: str):
        self.path: Path = path
        self.fernet: Fernet = Fernet(key)

        if self.path.is_dir():
            raise IsADirectoryError(self.path)


    def load(self) -> dict | None:
        if not self.path.exists():
            return None

        token = self.path.read_bytes()
        plaintext = self.fernet.decrypt(token)
        return json.loads(plaintext)


    def save(self, *, data: dict) -> None:
        plaintext = json.dumps(data).encode()
        token = self.fernet.encrypt(plaintext)

        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_file_bytes(path=self.path, data=token)


        
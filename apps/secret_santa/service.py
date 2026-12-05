import threading
from apps.secret_santa.config import SecretSantaConfig
from apps.secret_santa.models.event_summary import EventSummary
from apps.secret_santa.models.state import State
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from utils.snapshot import EncryptedSnapshot


class SecretSantaService:
    def __init__(self, *, data_dir: Path):
        self.config: SecretSantaConfig = SecretSantaConfig()

        self.lock: threading.Lock = threading.Lock()
        self.snapshot = EncryptedSnapshot(
            path=data_dir / "secret-santa" / "state.enc",
            key=self.config.STATE_KEY.get_secret_value()
        )

        data = self.snapshot.load()
        self.state = State.model_validate(data) if data is not None else State()


    @contextmanager
    def _mutate(self) -> Generator[State]:
        with self.lock:
            yield self.state
            self.snapshot.save(data=self.state.model_dump(mode="json"))


    def event_summary(self) -> EventSummary:
        with self.lock:
            return EventSummary(
                settings=self.state.event.model_copy(),
                signup_open=self.state.assignments is None,
                participant_count=len(self.state.participants)
            )

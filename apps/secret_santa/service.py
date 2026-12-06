import hmac
import secrets
import threading
import uuid
from apps.secret_santa.config import SecretSantaConfig
from apps.secret_santa import errors
from apps.secret_santa import models
from collections.abc import Generator
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from utils import security, snapshot


class SecretSantaService:
    def __init__(self, *, data_dir: Path):
        self.config = SecretSantaConfig()
        self.lock = threading.Lock()
        self.snapshot = snapshot.EncryptedSnapshot(
            path=data_dir / "secret-santa" / "state.enc",
            key=self.config.STATE_KEY.get_secret_value()
        )

        data = self.snapshot.load()
        self.state = models.State.model_validate(data) if data is not None else models.State()

        self.sessions: dict[str, models.Session] = {}
        self.login_attempts: dict[str, tuple[int, datetime | None]] = {}

        self.dummy_hash = security.hash_password(password=security.new_token())


    @contextmanager
    def _mutate(self) -> Generator[models.State]:
        with self.lock:
            yield self.state
            self.snapshot.save(data=self.state.model_dump(mode="json"))


    def event_summary(self) -> models.EventSummary:
        with self.lock:
            return models.EventSummary(
                settings=self.state.event.model_copy(),
                signup_open=self.state.assignments is None,
                participant_count=len(self.state.participants)
            )


    def _create_session(self, *, participant_id: str) -> str:
        # Call this while holding self.lock
        token = security.new_token()
        self.sessions[security.hash_token(token=token)] = models.Session(
            participant_id=participant_id,
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        )

        return token


    def _end_sessions_for(self, *, participant_id: str) -> None:
        # Call this while holding self.lock
        remaining = {}

        for token_hash, session in self.sessions.items():
            if session.participant_id == participant_id:
                continue

            remaining[token_hash] = session

        self.sessions = remaining


    def _recipient_info(self, *, participant_id: str) -> models.RecipientInfo | None:
        # Call this while holding self.lock
        recipient = None

        if self.state.assignments is not None:
            recipient_id = self.state.assignments.get(participant_id)
            recipient_data = self.state.participants.get(recipient_id)
            recipient = models.RecipientInfo(
                name=recipient_data.name,
                address=recipient_data.address
            )

        return recipient


    def signup(self, *, join_code: str, name: str, password: str, address: str) -> str:
        expected = self.config.JOIN_CODE.get_secret_value()
        
        if not hmac.compare_digest(join_code.encode(), expected.encode()):
            raise errors.InvalidJoinCodeError()

        hashed_password = security.hash_password(password=password)

        with self._mutate() as state:
            if state.assignments is not None:
                raise errors.SignupClosedError()

            for user in state.participants.values():
                if user.name.casefold() == name.casefold():
                    raise errors.NameTakenError()

            participant_id = str(uuid.uuid4())
            state.participants[participant_id] = models.Participant(
                id=participant_id,
                name=name,
                password_hash=hashed_password,
                address=address,
            )

            return self._create_session(participant_id=participant_id)


    def login(self, *, name: str, password: str) -> str:
        with self.lock:
            # Check if user is locked out
            _, locked_until = self.login_attempts.get(name.casefold(), (0, None))
            if locked_until is not None and locked_until > datetime.now(timezone.utc):
                raise errors.LockedOutError()

            # Find participant in participants list
            participant = None
            for user in self.state.participants.values():
                if user.name.casefold() == name.casefold():
                    participant = user
                    break

            # Prepare hash for user regardless of if they exist
            hash = self.dummy_hash if participant is None else participant.password_hash

        # Validate user's password
        valid_password = security.verify_password(hash=hash, password=password)

        with self.lock:
            if not valid_password or participant is None:
                failures, _ = self.login_attempts.get(name.casefold(), (0, None))

                if failures + 1 >= 5:
                    self.login_attempts[name.casefold()] = (0, datetime.now(timezone.utc) + timedelta(minutes=15))
                else:
                    self.login_attempts[name.casefold()] = (failures + 1, None)
                raise errors.InvalidCredentialError()
            
            self.login_attempts.pop(name.casefold(), None)
            return self._create_session(participant_id=participant.id)


    def participant_for_token(self, *, token: str) -> str | None:
        with self.lock:
            session = self.sessions.get(security.hash_token(token=token))

            if session is None or session.expires_at <= datetime.now(timezone.utc):
                return None

            return session.participant_id


    def logout(self, *, token: str) -> None:
        with self.lock:
            self.sessions.pop(security.hash_token(token=token), None)


    def me(self, *, participant_id: str) -> models.ParticipantInfo | None:
        with self.lock:
            participant = self.state.participants.get(participant_id)

            if participant is None:
                return None

            recipient = self._recipient_info(participant_id=participant.id)

            return models.ParticipantInfo(
                name=participant.name,
                address=participant.address,
                recipient=recipient,
            )


    def update_address(self, *, participant_id: str, address: str) -> models.ParticipantInfo:
        with self._mutate() as state:
            participant = state.participants.get(participant_id)

            if participant is None:
                raise errors.ParticipantNotFoundError()

            participant.address = address
            recipient = self._recipient_info(participant_id=participant.id)

            return models.ParticipantInfo(
                name=participant.name,
                address=participant.address,
                recipient=recipient
            )


    def remove_participant(self, *, participant_id: str) -> None:
        with self._mutate() as state:
            if state.assignments is not None:
                raise errors.AlreadyDrawnError()
            if state.participants.pop(participant_id, None) is None:
                raise errors.ParticipantNotFoundError()
            self._end_sessions_for(participant_id=participant_id)


    def reset_password(self, *, participant_id: str) -> str:
        temporary_password = secrets.token_urlsafe(16)
        new_hash = security.hash_password(password=temporary_password)

        with self._mutate() as state:
            participant = state.participants.get(participant_id)
            if participant is None:
                raise errors.ParticipantNotFoundError()
            participant.password_hash = new_hash
            self._end_sessions_for(participant_id=participant_id)
            self.login_attempts.pop(participant.name.casefold(), None)

        return temporary_password


    def list_participants(self) -> list[models.ParticipantSummary]:
        with self.lock:
            participant_summaries = []

            for participant in self.state.participants.values():
                participant_summaries.append(
                    models.ParticipantSummary(
                        id=participant.id,
                        name=participant.name
                    )
                )

            return participant_summaries


    def set_event(self, *, budget: int | None, ship_by: date | None) -> None:
        with self._mutate() as state:
            state.event.budget = budget
            state.event.ship_by = ship_by


    def draw(self) -> None:
        with self._mutate() as state:
            if state.assignments is not None:
                raise errors.AlreadyDrawnError()
            if len(state.participants) < 3:
                raise errors.NotEnoughParticipantsError()

            ids = [id for id in state.participants.keys()]
            secrets.SystemRandom().shuffle(ids)

            state.assignments = {}
            for i in range(len(ids)):
                state.assignments[ids[i]] = ids[(i+1) % len(ids)]


    def reset_draw(self) -> None:
        with self._mutate() as state:
            state.assignments = None

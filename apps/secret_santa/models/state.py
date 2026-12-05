from apps.secret_santa.models.event_settings import EventSettings
from apps.secret_santa.models.participant import Participant
from pydantic import BaseModel, Field

class State(BaseModel):
    participants: dict[str, Participant] = Field(default_factory=dict)
    assignments: dict[str, str] | None = None
    event: EventSettings = Field(default_factory=EventSettings)
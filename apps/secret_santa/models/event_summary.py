from apps.secret_santa.models.event_settings import EventSettings
from pydantic import BaseModel

class EventSummary(BaseModel):
    settings: EventSettings
    signup_open: bool
    participant_count: int

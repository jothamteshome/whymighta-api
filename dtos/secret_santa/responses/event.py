from datetime import date
from dtos.base import CamelModel

class EventResponse(CamelModel):
    budget: int | None
    ship_by: date | None
    signup_open: bool
    participant_count: int
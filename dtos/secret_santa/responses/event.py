from datetime import date
from dtos.base import CamelModel

class Event(CamelModel):
    budget: int | None
    ship_by: date | None
    signup_open: bool
    participant_count: int
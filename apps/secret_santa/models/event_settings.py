from datetime import date
from pydantic import BaseModel

class EventSettings(BaseModel):
    budget: int | None = None
    ship_by: date | None = None
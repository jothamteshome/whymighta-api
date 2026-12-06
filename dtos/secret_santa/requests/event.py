from datetime import date
from dtos.base import CamelModel
from pydantic import Field
from typing import Annotated

class UpdateEventRequest(CamelModel):
    budget: Annotated[int, Field(ge=0, le=100_000)] | None
    ship_by: date | None
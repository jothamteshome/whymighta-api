from dtos.base import CamelModel
from pydantic import Field, StringConstraints
from typing import Annotated

class SignupRequest(CamelModel):
    join_code: str
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    password: Annotated[str, Field(min_length=15, max_length=128)]
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
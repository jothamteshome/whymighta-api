from dtos.base import CamelModel
from pydantic import Field, StringConstraints
from typing import Annotated

class LoginRequest(CamelModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    password: Annotated[str, Field(max_length=128)]

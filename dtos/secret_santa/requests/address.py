from dtos.base import CamelModel
from pydantic import StringConstraints
from typing import Annotated

class UpdateAddressRequest(CamelModel):
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
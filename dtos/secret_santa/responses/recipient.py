from dtos.base import CamelModel

class RecipientResponse(CamelModel):
    name: str
    address: str
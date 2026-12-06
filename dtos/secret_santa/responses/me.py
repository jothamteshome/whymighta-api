from dtos.base import CamelModel
from dtos.secret_santa.responses.recipient import RecipientResponse

class MeResponse(CamelModel):
    name: str
    address: str
    recipient: RecipientResponse | None = None
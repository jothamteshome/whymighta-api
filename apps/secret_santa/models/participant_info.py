from apps.secret_santa.models.recipient_info import RecipientInfo
from pydantic import BaseModel

class ParticipantInfo(BaseModel):
    name: str
    address: str
    recipient: RecipientInfo | None = None
from pydantic import BaseModel

class ParticipantInfo(BaseModel):
    name: str
    address: str
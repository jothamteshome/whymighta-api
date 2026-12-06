from pydantic import BaseModel

class ParticipantSummary(BaseModel):
    id: str
    name: str
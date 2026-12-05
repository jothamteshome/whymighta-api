from datetime import datetime
from pydantic import BaseModel

class Session(BaseModel):
    participant_id: str
    expires_at: datetime

from pydantic import BaseModel

class RecipientInfo(BaseModel):
    name: str
    address: str
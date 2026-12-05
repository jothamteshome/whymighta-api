from pydantic import BaseModel

class Me(BaseModel):
    name: str
    address: str
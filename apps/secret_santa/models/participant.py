from pydantic import BaseModel

class Participant(BaseModel):
    id: str
    name: str
    password_hash: str
    address: str
    must_change_password: bool = False
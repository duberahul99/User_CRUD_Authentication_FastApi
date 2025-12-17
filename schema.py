
from pydantic import BaseModel
from typing import Optional
from pydantic import EmailStr

class UserCreate(BaseModel):
    userName: str
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    userName: Optional[str] = None
    email: Optional[EmailStr] = None

class UserOut(BaseModel):
    userID: int
    userName: str
    email: EmailStr

    model_config = {"from_attributes": True}

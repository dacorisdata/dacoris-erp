from pydantic import BaseModel, EmailStr
from typing import Optional

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: int
    role: str
    institution_id: Optional[int] = None
    full_name: str

class RefreshRequest(BaseModel):
    refresh_token: str

class UserOut(BaseModel):
    id: int
    email: str
    first_name: str
    last_name: str
    role: str
    institution_id: Optional[int]
    is_active: bool

    class Config:
        from_attributes = True

from pydantic import BaseModel, EmailStr, Field
from typing import Optional

class UserCreate(BaseModel):
    name: str = Field(..., min_length=1)
    email: EmailStr
    password: str = Field(..., min_length=6)
    prn: Optional[str] = None
    division: Optional[str] = None
    year: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserProfileUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1)
    prn: Optional[str] = None
    division: Optional[str] = None
    year: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    name: str
    email: EmailStr
    role: str
    committee_id: Optional[str] = None
    is_active: bool
    prn: Optional[str] = None
    division: Optional[str] = None
    year: Optional[str] = None

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


from pydantic import BaseModel, EmailStr, Field
from typing import Optional

class CommitteeCreate(BaseModel):
    name: str = Field(..., min_length=1)
    code: str = Field(..., min_length=1)
    description: Optional[str] = None
    logo: Optional[str] = None
    email: Optional[EmailStr] = None
    is_active: bool = True

class CommitteeUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1)
    description: Optional[str] = None
    logo: Optional[str] = None
    email: Optional[EmailStr] = None

class CommitteeStatusUpdate(BaseModel):
    is_active: bool

class CommitteeResponse(BaseModel):
    id: str
    name: str
    code: str
    description: Optional[str] = None
    logo: Optional[str] = None
    email: Optional[str] = None
    is_active: bool


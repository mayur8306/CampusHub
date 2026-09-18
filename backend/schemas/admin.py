from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

class AdminCreate(BaseModel):
    name: str = Field(..., min_length=1)
    email: EmailStr
    password: str = Field(..., min_length=6)
    committee_id: str = Field(..., description="MongoDB ObjectId of the committee")

class AdminUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1)
    email: Optional[EmailStr] = None
    committee_id: Optional[str] = None

class AdminStatusUpdate(BaseModel):
    is_active: bool

class AdminResponse(BaseModel):
    id: str
    name: str
    email: EmailStr
    role: str
    committee_id: Optional[str] = None
    committee_name: Optional[str] = None
    committee_code: Optional[str] = None
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


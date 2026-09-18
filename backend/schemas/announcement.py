from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class AnnouncementCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=150)
    content: str = Field(..., min_length=5)
    committee_id: Optional[str] = None
    status: str = Field("draft", pattern="^(draft|published|archived)$")
    priority: str = Field("normal", pattern="^(normal|important|urgent)$")

class AnnouncementUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=150)
    content: Optional[str] = Field(None, min_length=5)
    status: Optional[str] = Field(None, pattern="^(draft|published|archived)$")
    priority: Optional[str] = Field(None, pattern="^(normal|important|urgent)$")

class AnnouncementStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(draft|published|archived)$")

class AnnouncementResponse(BaseModel):
    id: str
    title: str
    content: str
    committee_id: Optional[str] = None
    committee_name: Optional[str] = None
    created_by: str
    created_by_name: str
    created_at: datetime
    updated_at: datetime
    published_at: Optional[datetime] = None
    status: str
    priority: str


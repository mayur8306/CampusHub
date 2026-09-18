from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class FeedbackCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(None, max_length=500)

class FeedbackUpdate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(None, max_length=500)

class FeedbackResponse(BaseModel):
    id: str
    event_id: str
    student_id: str
    student_name: str
    rating: int
    comment: Optional[str] = None
    created_at: datetime
    updated_at: datetime


from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field

class RegistrationModel(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    event_id: str
    student_id: str
    status: str = "registered"  # "registered" or "cancelled"
    qr_token: str
    attended: bool = False
    attended_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        populate_by_name = True


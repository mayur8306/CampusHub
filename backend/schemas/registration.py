from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from enum import Enum

class RegistrationStatus(str, Enum):
    registered = "registered"
    cancelled = "cancelled"

class RegistrationResponse(BaseModel):
    id: str
    event_id: str
    student_id: str
    status: str
    qr_token: str
    attended: bool
    attended_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    event_title: Optional[str] = None
    committee_name: Optional[str] = None
    committee_code: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    venue: Optional[str] = None
    poster_url: Optional[str] = None


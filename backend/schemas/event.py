from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime
from enum import Enum

class EventType(str, Enum):
    workshop = "workshop"
    seminar = "seminar"
    competition = "competition"
    hackathon = "hackathon"
    webinar = "webinar"
    cultural = "cultural"
    sports = "sports"
    other = "other"

class EventStatus(str, Enum):
    draft = "draft"
    published = "published"
    completed = "completed"
    cancelled = "cancelled"

class EventCreate(BaseModel):
    title: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    committee_code: Optional[str] = None # For Super Admin to pass if needed
    start_date: str # ISO format or YYYY-MM-DD
    end_date: str
    event_date: Optional[str] = None # Deprecated, kept for backward compatibility
    start_time: str
    end_time: str
    venue: str
    event_type: EventType
    poster_url: Optional[str] = None
    website_url: Optional[str] = None
    additional_info: Optional[str] = None
    registration_required: bool = False
    registration_deadline: Optional[str] = None
    max_participants: Optional[int] = None
    status: EventStatus = EventStatus.draft

    @validator('max_participants')
    def validate_max_participants(cls, v):
        if v is not None and v <= 0:
            raise ValueError("max_participants must be positive")
        return v

class EventUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1)
    description: Optional[str] = Field(None, min_length=1)
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    event_date: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    venue: Optional[str] = None
    event_type: Optional[EventType] = None
    poster_url: Optional[str] = None
    website_url: Optional[str] = None
    additional_info: Optional[str] = None
    registration_required: Optional[bool] = None
    registration_deadline: Optional[str] = None
    max_participants: Optional[int] = None
    status: Optional[EventStatus] = None

    @validator('max_participants')
    def validate_max_participants(cls, v):
        if v is not None and v <= 0:
            raise ValueError("max_participants must be positive")
        return v

class EventResponse(BaseModel):
    id: str
    title: str
    description: str
    committee_id: str
    committee_name: Optional[str] = None
    committee_code: Optional[str] = None
    created_by: str
    start_date: str
    end_date: str
    event_date: Optional[str] = None
    start_time: str
    end_time: str
    venue: str
    event_type: str
    poster_url: Optional[str] = None
    website_url: Optional[str] = None
    additional_info: Optional[str] = None
    registration_required: bool
    registration_deadline: Optional[str] = None
    max_participants: Optional[int] = None
    status: str
    created_at: datetime
    updated_at: datetime


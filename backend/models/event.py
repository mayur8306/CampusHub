from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field

class EventModel(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    title: str
    description: str
    committee_id: str
    created_by: str
    event_date: str
    start_time: str
    end_time: str
    venue: str
    event_type: str
    poster_url: Optional[str] = None
    registration_required: bool = False
    registration_deadline: Optional[str] = None
    max_participants: Optional[int] = None
    status: str = "draft"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        populate_by_name = True


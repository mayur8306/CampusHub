from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field

class CommitteeModel(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    name: str
    code: str
    description: Optional[str] = None
    logo: Optional[str] = None
    email: Optional[str] = None
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        populate_by_name = True


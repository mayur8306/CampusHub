from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class GalleryResponse(BaseModel):
    id: str
    event_id: str
    committee_id: str
    committee_name: str
    uploaded_by: str
    uploaded_by_name: str
    filename: str
    file_path: str
    caption: Optional[str] = None
    uploaded_at: datetime
    status: str


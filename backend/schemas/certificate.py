from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CertificateGenerateRequest(BaseModel):
    student_id: str

class CertificateResponse(BaseModel):
    id: str
    certificate_number: str
    event_id: str
    student_id: str
    registration_id: str
    student_name: str
    student_prn: Optional[str] = None
    student_division: Optional[str] = None
    student_year: Optional[str] = None
    event_name: str
    committee_name: str
    issued_at: datetime
    certificate_type: str
    status: str
    file_path: str


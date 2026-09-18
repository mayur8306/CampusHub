from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class AttendanceScanRequest(BaseModel):
    qr_token: str

class AttendanceResponse(BaseModel):
    success: bool
    message: str
    student_name: str
    student_email: str
    student_prn: Optional[str] = None
    student_division: Optional[str] = None
    student_year: Optional[str] = None
    event_title: str
    attended_at: datetime

class AttendanceRecord(BaseModel):
    registration_id: str
    student_id: str
    student_name: str
    student_email: str
    student_prn: Optional[str] = None
    student_division: Optional[str] = None
    student_year: Optional[str] = None
    registration_status: str
    attended: bool
    attended_at: Optional[datetime] = None

class AttendanceSummary(BaseModel):
    total_registrations: int
    total_attended: int
    total_not_attended: int
    attendance_percentage: float


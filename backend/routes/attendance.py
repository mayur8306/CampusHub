from fastapi import APIRouter, Depends, HTTPException, status
from bson import ObjectId
from database import db
from datetime import datetime, timezone

from schemas.attendance import (
    AttendanceScanRequest,
    AttendanceResponse,
    AttendanceRecord,
    AttendanceSummary
)
from schemas.user import UserResponse
from middleware.permissions import require_committee_admin

router = APIRouter(prefix="/api/events", tags=["attendance"])

def verify_event_ownership(event_id: str, current_user: UserResponse):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=400, detail="Invalid event ID")
        
    event = db.events.find_one({"_id": ObjectId(event_id)})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
        
    if current_user.role == "committee_admin" and str(event.get("committee_id")) != str(current_user.committee_id):
        raise HTTPException(status_code=403, detail="You do not have permission to manage attendance for this event")
        
    return event

@router.post("/{event_id}/attendance/scan", response_model=AttendanceResponse)
async def scan_attendance(
    event_id: str,
    payload: AttendanceScanRequest,
    current_user: UserResponse = Depends(require_committee_admin)
):
    event = verify_event_ownership(event_id, current_user)
    
    if event["status"] != "published":
        raise HTTPException(status_code=400, detail=f"Cannot mark attendance for {event['status']} event")
        
    # 1. Lookup registration by QR token
    reg = db.registrations.find_one({"qr_token": payload.qr_token})
    if not reg:
        raise HTTPException(status_code=404, detail="Invalid QR token or registration not found")
        
    # 2. Verify registration belongs to the event being scanned
    if str(reg.get("event_id")) != str(event_id):
        raise HTTPException(status_code=400, detail="QR pass does not belong to this event")
        
    # 3. Lookup event for this registration
    reg_event = db.events.find_one({"_id": ObjectId(reg["event_id"])})
    if not reg_event:
        raise HTTPException(status_code=404, detail="Event for this registration not found")
        
    # 4. Verify committee ownership against the scanning admin
    if current_user.role == "committee_admin":
        if str(reg_event.get("committee_id")) != str(current_user.committee_id):
            raise HTTPException(status_code=403, detail="You are not authorized to scan QR passes for another committee's event")
            
    # 5. Verify registration status
    if reg["status"] != "registered":
        raise HTTPException(status_code=400, detail="Registration is not active")
        
    # 6. Verify duplicate attendance
    if reg.get("attended"):
        raise HTTPException(status_code=409, detail="Attendance already marked for this registration.")
        
    # Fetch student info
    student = db.users.find_one({"_id": ObjectId(reg["student_id"])})
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
        
    now = datetime.now(timezone.utc)
    
    # Update registration
    db.registrations.update_one(
        {"_id": reg["_id"]},
        {"$set": {
            "attended": True,
            "attended_at": now,
            "updated_at": now
        }}
    )
    
    return AttendanceResponse(
        success=True,
        message="Attendance marked successfully",
        student_name=student["name"],
        student_email=student["email"],
        student_prn=student.get("prn"),
        student_division=student.get("division"),
        student_year=student.get("year"),
        event_title=event["title"],
        attended_at=now
    )

@router.get("/{event_id}/attendance", response_model=list[AttendanceRecord])
async def get_attendance(event_id: str, current_user: UserResponse = Depends(require_committee_admin)):
    event = verify_event_ownership(event_id, current_user)
    
    registrations = db.registrations.find({"event_id": event_id})
    records = []
    
    # To optimize, we could fetch all users in one query
    student_ids = [ObjectId(r["student_id"]) for r in registrations.clone()]
    students = list(db.users.find({"_id": {"$in": student_ids}}))
    student_map = {str(s["_id"]): s for s in students}
    
    for r in registrations:
        s = student_map.get(r["student_id"], {})
        records.append(AttendanceRecord(
            registration_id=str(r["_id"]),
            student_id=r["student_id"],
            student_name=s.get("name", "Unknown"),
            student_email=s.get("email", "Unknown"),
            student_prn=s.get("prn"),
            student_division=s.get("division"),
            student_year=s.get("year"),
            registration_status=r["status"],
            attended=r.get("attended", False),
            attended_at=r.get("attended_at")
        ))
        
    return records

@router.get("/{event_id}/attendance/summary", response_model=AttendanceSummary)
async def get_attendance_summary(event_id: str, current_user: UserResponse = Depends(require_committee_admin)):
    event = verify_event_ownership(event_id, current_user)
    
    total = db.registrations.count_documents({"event_id": event_id, "status": "registered"})
    attended = db.registrations.count_documents({"event_id": event_id, "status": "registered", "attended": True})
    not_attended = total - attended
    
    percentage = 0.0
    if total > 0:
        percentage = round((attended / total) * 100, 2)
        
    return AttendanceSummary(
        total_registrations=total,
        total_attended=attended,
        total_not_attended=not_attended,
        attendance_percentage=percentage
    )


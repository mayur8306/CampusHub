from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from bson import ObjectId
from database import db
from middleware.permissions import require_committee_admin, require_student
from middleware.auth import get_current_user
from schemas.user import UserResponse
from schemas.certificate import CertificateResponse, CertificateGenerateRequest
from datetime import datetime, timezone
import uuid
import os
from utils.pdf_generator import generate_certificate_pdf, CERT_DIR

router = APIRouter(tags=["certificates"])


def verify_event_admin(event_id: str, current_user: UserResponse):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=400, detail="Invalid event ID")
    event = db.events.find_one({"_id": ObjectId(event_id)})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if current_user.role == "committee_admin" and str(event.get("committee_id")) != str(current_user.committee_id):
        raise HTTPException(status_code=403, detail="Not authorized for this committee's events")
    return event

from utils.email_service import send_certificate_email

def _generate_single_certificate(event, reg) -> dict:
    # Check if exists to prevent duplicates
    existing = db.certificates.find_one({"event_id": str(event["_id"]), "student_id": reg["student_id"]})
    if existing:
        return existing
        
    student = db.users.find_one({"_id": ObjectId(reg["student_id"])})
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
        
    committee = db.committees.find_one({"_id": ObjectId(event["committee_id"])})
    committee_name = committee["name"] if committee else "Unknown Committee"
    
    cert_number = f"CERT-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.now(timezone.utc)
    
    file_path = generate_certificate_pdf(
        certificate_number=cert_number,
        student_name=student["name"],
        event_name=event["title"],
        committee_name=committee_name,
        event_date=event.get("start_date", event.get("event_date")),
        issue_date=now
    )
    
    doc = {
        "certificate_number": cert_number,
        "event_id": str(event["_id"]),
        "student_id": str(student["_id"]),
        "registration_id": str(reg["_id"]),
        "student_name": student["name"],
        "student_prn": student.get("prn"),
        "student_division": student.get("division"),
        "student_year": student.get("year"),
        "event_name": event["title"],
        "committee_name": committee_name,
        "issued_at": now,
        "certificate_type": "Participation",
        "status": "valid",
        "file_path": file_path
    }
    
    try:
        res = db.certificates.insert_one(doc)
        doc["_id"] = res.inserted_id
        
        # Send email silently, failing email doesn't fail cert generation
        send_certificate_email(
            student_email=student["email"],
            student_name=student["name"],
            event_name=event["title"],
            file_path=file_path
        )
        
        return doc
    except Exception:
        # If there's a race condition duplicate key
        return db.certificates.find_one({"event_id": str(event["_id"]), "student_id": reg["student_id"]})

@router.post("/api/events/{event_id}/certificates/generate", response_model=CertificateResponse)
async def generate_certificate(event_id: str, data: CertificateGenerateRequest, current_user: UserResponse = Depends(require_committee_admin)):
    event = verify_event_admin(event_id, current_user)
    
    reg = db.registrations.find_one({
        "event_id": event_id,
        "student_id": data.student_id
    })
    
    if not reg:
        raise HTTPException(status_code=404, detail="Registration not found")
        
    if reg.get("status") != "registered":
        raise HTTPException(status_code=400, detail="Registration must be active")
        
    if not reg.get("attended"):
        raise HTTPException(status_code=400, detail="Student must have attended the event")
        
    # Ensure event is completed
    end_date_str = event.get("end_date") or event.get("event_date")
    end_time_str = event.get("end_time") or "23:59"
    try:
        event_end = datetime.strptime(f"{end_date_str} {end_time_str}", "%Y-%m-%d %H:%M")
        if event_end > datetime.now():
            raise HTTPException(status_code=400, detail="Certificates will be available after the event is completed and attendance is verified.")
    except ValueError:
        pass

        
    existing = db.certificates.find_one({"event_id": event_id, "student_id": data.student_id})
    if existing:
        raise HTTPException(status_code=409, detail="Certificate already exists for this student and event")
        
    doc = _generate_single_certificate(event, reg)
    doc["id"] = str(doc["_id"])
    return CertificateResponse(**doc)

@router.post("/api/events/{event_id}/certificates/generate-all")
async def generate_all_certificates(event_id: str, current_user: UserResponse = Depends(require_committee_admin)):
    event = verify_event_admin(event_id, current_user)
    
    regs = list(db.registrations.find({
        "event_id": event_id,
        "status": "registered",
        "attended": True
    }))
    
    count = 0
    for reg in regs:
        # check if already exists
        existing = db.certificates.find_one({"event_id": event_id, "student_id": reg["student_id"]})
        if not existing:
            _generate_single_certificate(event, reg)
            count += 1
            
    return {"success": True, "generated_count": count}

@router.get("/api/certificates", response_model=list[CertificateResponse])
async def get_certificates(current_user: UserResponse = Depends(get_current_user)):
    if current_user.role == "student":
        cursor = db.certificates.find({"student_id": current_user.id}).sort("issued_at", -1)
    elif current_user.role == "committee_admin":
        cid_query = [current_user.committee_id, ObjectId(current_user.committee_id)] if ObjectId.is_valid(current_user.committee_id) else [current_user.committee_id]
        events = db.events.find({"committee_id": {"$in": cid_query}})
        event_ids = [str(e["_id"]) for e in events]
        cursor = db.certificates.find({"event_id": {"$in": event_ids}}).sort("issued_at", -1)
    else: # super_admin
        cursor = db.certificates.find().sort("issued_at", -1)
        
    results = []
    for doc in cursor:
        doc["id"] = str(doc["_id"])
        results.append(CertificateResponse(**doc))
    return results

@router.get("/api/events/{event_id}/certificates", response_model=list[CertificateResponse])
async def get_event_certificates(event_id: str, current_user: UserResponse = Depends(require_committee_admin)):
    verify_event_admin(event_id, current_user)
    cursor = db.certificates.find({"event_id": event_id}).sort("issued_at", -1)
    results = []
    for doc in cursor:
        doc["id"] = str(doc["_id"])
        results.append(CertificateResponse(**doc))
    return results

@router.get("/api/certificates/{certificate_id}", response_model=CertificateResponse)
async def get_certificate(certificate_id: str, current_user: UserResponse = Depends(get_current_user)):
    if not ObjectId.is_valid(certificate_id):
        raise HTTPException(status_code=400, detail="Invalid certificate ID")
        
    cert = db.certificates.find_one({"_id": ObjectId(certificate_id)})
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found")
        
    if current_user.role == "student":
        if cert["student_id"] != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to view this certificate")
    elif current_user.role == "committee_admin":
        event = db.events.find_one({"_id": ObjectId(cert["event_id"])})
        if not event or event["committee_id"] != current_user.committee_id:
            raise HTTPException(status_code=403, detail="Not authorized to view this certificate")
            
    cert["id"] = str(cert["_id"])
    return CertificateResponse(**cert)

@router.get("/api/certificates/{certificate_id}/download")
async def download_certificate(certificate_id: str, current_user: UserResponse = Depends(get_current_user)):
    if not ObjectId.is_valid(certificate_id):
        raise HTTPException(status_code=400, detail="Invalid certificate ID")
        
    cert = db.certificates.find_one({"_id": ObjectId(certificate_id)})
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found")
        
    if current_user.role == "student":
        if cert["student_id"] != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to download this certificate")
    elif current_user.role == "committee_admin":
        event = db.events.find_one({"_id": ObjectId(cert["event_id"])})
        if not event or event["committee_id"] != current_user.committee_id:
            raise HTTPException(status_code=403, detail="Not authorized to download this certificate")
            
    filename = os.path.basename(cert["file_path"])
    actual_path = os.path.join(CERT_DIR, filename)
    
    if not os.path.exists(actual_path):
        raise HTTPException(status_code=404, detail="Certificate file missing from server")
        
    return FileResponse(
        path=actual_path,
        filename=f"CampusHub_{cert['certificate_number']}.pdf",
        media_type="application/pdf"
    )


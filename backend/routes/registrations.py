from fastapi import APIRouter, Depends, HTTPException, status
from bson import ObjectId
from database import db
import uuid
import pymongo
from schemas.registration import RegistrationResponse, RegistrationStatus
from schemas.user import UserResponse
from middleware.auth import get_current_user
from middleware.permissions import require_student
from datetime import datetime, timezone

router = APIRouter(tags=["registrations"])

# Ensure index for duplicate registration prevention
try:
    db.registrations.create_index([("event_id", 1), ("student_id", 1)], unique=True)
except Exception:
    pass

def format_registration(reg_doc) -> RegistrationResponse:
    return RegistrationResponse(
        id=str(reg_doc["_id"]),
        event_id=reg_doc["event_id"],
        student_id=reg_doc["student_id"],
        status=reg_doc["status"],
        qr_token=reg_doc["qr_token"],
        attended=reg_doc.get("attended", False),
        attended_at=reg_doc.get("attended_at"),
        created_at=reg_doc["created_at"],
        updated_at=reg_doc["updated_at"],
        event_title=reg_doc.get("event_title"),
        committee_name=reg_doc.get("committee_name"),
        committee_code=reg_doc.get("committee_code"),
        start_date=reg_doc.get("start_date"),
        end_date=reg_doc.get("end_date"),
        start_time=reg_doc.get("start_time"),
        end_time=reg_doc.get("end_time"),
        venue=reg_doc.get("venue"),
        poster_url=reg_doc.get("poster_url")
    )

@router.post("/api/events/{event_id}/register", response_model=RegistrationResponse, status_code=status.HTTP_201_CREATED)
async def register_for_event(event_id: str, current_user: UserResponse = Depends(require_student)):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=400, detail="Invalid event ID")
        
    event = db.events.find_one({"_id": ObjectId(event_id)})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
        
    if event.get("status") != "published":
        raise HTTPException(status_code=400, detail="Cannot register for unpublished/draft/cancelled events")
        
    if not event.get("registration_required", False):
        raise HTTPException(status_code=400, detail="Event does not require registration")
        
    deadline_str = event.get("registration_deadline")
    if deadline_str:
        try:
            # Assuming ISO format. Using simple comparison for YYYY-MM-DD or datetime
            deadline = datetime.fromisoformat(deadline_str.replace("Z", "+00:00"))
            if datetime.now(timezone.utc) > deadline:
                raise HTTPException(status_code=400, detail="Registration deadline has passed")
        except ValueError:
            pass # Ignore malformed date
            
    max_parts = event.get("max_participants")
    if max_parts is not None and max_parts > 0:
        current_count = db.registrations.count_documents({
            "event_id": event_id,
            "status": RegistrationStatus.registered.value
        })
        if current_count >= max_parts:
            raise HTTPException(status_code=400, detail="Event has reached maximum capacity")
            
    existing_reg = db.registrations.find_one({
        "event_id": event_id,
        "student_id": current_user.id
    })
    
    if existing_reg:
        if existing_reg.get("status") == RegistrationStatus.registered.value:
            raise HTTPException(status_code=409, detail="Student is already registered for this event")
        elif existing_reg.get("status") == RegistrationStatus.cancelled.value:
            # Reactivate registration
            new_qr = str(uuid.uuid4())
            now = datetime.now(timezone.utc)
            db.registrations.update_one(
                {"_id": existing_reg["_id"]},
                {"$set": {
                    "status": RegistrationStatus.registered.value,
                    "qr_token": new_qr,
                    "attended": False,
                    "attended_at": None,
                    "updated_at": now
                }}
            )
            updated_reg = db.registrations.find_one({"_id": existing_reg["_id"]})
            # FastAPI expects to return HTTP_201_CREATED for this route by default if successful, 
            # though it's technically an update, returning 201 matches normal flow.
            return format_registration(updated_reg)
        else:
            raise HTTPException(status_code=409, detail="Student is already registered for this event")

    new_reg = {
        "event_id": event_id,
        "student_id": current_user.id,
        "status": RegistrationStatus.registered.value,
        "qr_token": str(uuid.uuid4()),
        "attended": False,
        "attended_at": None,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    }
    
    try:
        result = db.registrations.insert_one(new_reg)
        new_reg["_id"] = result.inserted_id
        return format_registration(new_reg)
    except pymongo.errors.DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Student is already registered for this event")

@router.get("/api/events/{event_id}/registration", response_model=RegistrationResponse)
async def get_my_registration(event_id: str, current_user: UserResponse = Depends(require_student)):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=400, detail="Invalid event ID")
        
    reg = db.registrations.find_one({"event_id": event_id, "student_id": current_user.id})
    if not reg:
        raise HTTPException(status_code=404, detail="Registration not found")
        
    return format_registration(reg)

@router.get("/api/registrations", response_model=list[RegistrationResponse])
async def get_registrations(current_user: UserResponse = Depends(get_current_user)):
    if current_user.role == "student":
        cursor = db.registrations.find({"student_id": current_user.id}).sort("created_at", -1)
    elif current_user.role == "committee_admin":
        cid_query = [current_user.committee_id, ObjectId(current_user.committee_id)] if ObjectId.is_valid(current_user.committee_id) else [current_user.committee_id]
        events = db.events.find({"committee_id": {"$in": cid_query}})
        event_ids = [str(e["_id"]) for e in events]
        cursor = db.registrations.find({"event_id": {"$in": event_ids}}).sort("created_at", -1)
    else: # super_admin
        cursor = db.registrations.find().sort("created_at", -1)
        
    results = []
    # Fetch all relevant events at once
    regs = list(cursor)
    event_ids = list(set([r["event_id"] for r in regs]))
    events_db = list(db.events.find({"_id": {"$in": [ObjectId(eid) for eid in event_ids if ObjectId.is_valid(eid)]}}))
    events_map = {str(e["_id"]): e for e in events_db}
    
    committee_ids = list(set([e.get("committee_id") for e in events_db if e.get("committee_id")]))
    committees_db = list(db.committees.find({"_id": {"$in": [ObjectId(cid) for cid in committee_ids if ObjectId.is_valid(cid)]}}))
    committees_map = {str(c["_id"]): c for c in committees_db}
    
    for r in regs:
        e = events_map.get(r["event_id"])
        if e:
            c = committees_map.get(e.get("committee_id"))
            r["event_title"] = e.get("title")
            r["committee_name"] = c.get("name") if c else None
            r["committee_code"] = c.get("code") if c else None
            r["start_date"] = e.get("start_date") or e.get("event_date")
            r["end_date"] = e.get("end_date") or e.get("event_date")
            r["start_time"] = e.get("start_time")
            r["end_time"] = e.get("end_time")
            r["venue"] = e.get("venue")
            r["poster_url"] = e.get("poster_url")
        results.append(format_registration(r))
        
    return results

@router.get("/api/registrations/{registration_id}", response_model=RegistrationResponse)
async def get_registration_by_id(registration_id: str, current_user: UserResponse = Depends(get_current_user)):
    if not ObjectId.is_valid(registration_id):
        raise HTTPException(status_code=400, detail="Invalid registration ID")
        
    reg = db.registrations.find_one({"_id": ObjectId(registration_id)})
    if not reg:
        raise HTTPException(status_code=404, detail="Registration not found")
        
    if current_user.role == "student":
        if reg["student_id"] != current_user.id:
            raise HTTPException(status_code=403, detail="You do not have permission to view this registration")
    elif current_user.role == "committee_admin":
        event = db.events.find_one({"_id": ObjectId(reg["event_id"])})
        if not event or str(event.get("committee_id")) != str(current_user.committee_id):
            raise HTTPException(status_code=403, detail="You do not have permission to view this registration")
            
    return format_registration(reg)

@router.patch("/api/registrations/{registration_id}/cancel", response_model=RegistrationResponse)
async def cancel_registration(registration_id: str, current_user: UserResponse = Depends(get_current_user)):
    if not ObjectId.is_valid(registration_id):
        raise HTTPException(status_code=400, detail="Invalid registration ID")
        
    reg = db.registrations.find_one({"_id": ObjectId(registration_id)})
    if not reg:
        raise HTTPException(status_code=404, detail="Registration not found")
        
    if current_user.role == "student":
        if reg["student_id"] != current_user.id:
            raise HTTPException(status_code=403, detail="You do not have permission to cancel this registration")
    elif current_user.role == "committee_admin":
        event = db.events.find_one({"_id": ObjectId(reg["event_id"])})
        if not event or str(event.get("committee_id")) != str(current_user.committee_id):
            raise HTTPException(status_code=403, detail="You do not have permission to cancel this registration")
            
    if reg["status"] == RegistrationStatus.cancelled.value:
        return format_registration(reg)
        
    db.registrations.update_one(
        {"_id": ObjectId(registration_id)},
        {"$set": {"status": RegistrationStatus.cancelled.value, "updated_at": datetime.now(timezone.utc)}}
    )
    
    updated_reg = db.registrations.find_one({"_id": ObjectId(registration_id)})
    return format_registration(updated_reg)


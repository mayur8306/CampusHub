from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId
from database import db
from middleware.auth import get_current_user
from schemas.user import UserResponse
from schemas.feedback import FeedbackCreate, FeedbackUpdate, FeedbackResponse
from datetime import datetime, timezone
import pymongo

router = APIRouter(tags=["feedback"])

try:
    db.feedback.create_index([("event_id", 1), ("student_id", 1)], unique=True)
    db.feedback.create_index("event_id")
    db.feedback.create_index("student_id")
    db.feedback.create_index("created_at")
except Exception:
    pass

@router.post("/api/events/{event_id}/feedback", response_model=FeedbackResponse)
async def submit_feedback(
    event_id: str,
    data: FeedbackCreate,
    current_user: UserResponse = Depends(get_current_user)
):
    if current_user.role != "student":
        raise HTTPException(status_code=403, detail="Only students can submit feedback")

    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=400, detail="Invalid event ID")

    event = db.events.find_one({"_id": ObjectId(event_id)})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
        
    # Check registration and attendance
    reg = db.registrations.find_one({"event_id": event_id, "student_id": current_user.id})
    if not reg:
        raise HTTPException(status_code=403, detail="Not registered for this event")
        
    if reg.get("status") != "registered":
        raise HTTPException(status_code=403, detail="Registration is not active")
        
    if not reg.get("attended", False):
        raise HTTPException(status_code=403, detail="You must attend the event to leave feedback")
        
    # Check if event is completed/past
    e_date = event.get("end_date", event.get("event_date"))
    e_time = event.get("end_time")
    now = datetime.now(timezone.utc)
    if e_date and e_time:
        try:
            end_dt = datetime.fromisoformat(f"{e_date}T{e_time}:00").replace(tzinfo=timezone.utc)
            if now < end_dt:
                raise HTTPException(status_code=400, detail="Cannot leave feedback before the event has ended")
        except Exception:
            pass

    # Check for duplicates
    existing = db.feedback.find_one({"event_id": event_id, "student_id": current_user.id})
    if existing:
        raise HTTPException(status_code=409, detail="Feedback already submitted")

    now = datetime.now(timezone.utc)
    doc = {
        "event_id": event_id,
        "student_id": current_user.id,
        "student_name": current_user.name,
        "rating": data.rating,
        "comment": data.comment,
        "created_at": now,
        "updated_at": now
    }
    
    try:
        result = db.feedback.insert_one(doc)
    except pymongo.errors.DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Feedback already submitted")
        
    doc["_id"] = result.inserted_id
    doc["id"] = str(doc["_id"])
    
    return FeedbackResponse(**doc)

@router.get("/api/events/{event_id}/feedback", response_model=list[FeedbackResponse])
async def get_event_feedback(event_id: str, current_user: UserResponse = Depends(get_current_user)):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=400, detail="Invalid event ID")
        
    event = db.events.find_one({"_id": ObjectId(event_id)})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
        
    if current_user.role == "student":
        # Student sees only their own feedback for this event
        cursor = db.feedback.find({"event_id": event_id, "student_id": current_user.id}).sort("created_at", -1)
    elif current_user.role == "committee_admin":
        if str(event.get("committee_id")) != str(current_user.committee_id):
            raise HTTPException(status_code=403, detail="Not authorized to view this event's feedback")
        cursor = db.feedback.find({"event_id": event_id}).sort("created_at", -1)
    else:
        # Super admin sees all
        cursor = db.feedback.find({"event_id": event_id}).sort("created_at", -1)
        
    results = []
    for doc in cursor:
        doc["id"] = str(doc["_id"])
        results.append(FeedbackResponse(**doc))
    return results

@router.get("/api/feedback", response_model=list[FeedbackResponse])
async def get_all_feedback(current_user: UserResponse = Depends(get_current_user)):
    if current_user.role == "student":
        cursor = db.feedback.find({"student_id": current_user.id}).sort("created_at", -1)
    elif current_user.role == "committee_admin":
        cid_query = [current_user.committee_id, ObjectId(current_user.committee_id)] if ObjectId.is_valid(current_user.committee_id) else [current_user.committee_id]
        events = list(db.events.find({"committee_id": {"$in": cid_query}}, {"_id": 1}))
        event_ids = [str(e["_id"]) for e in events]
        cursor = db.feedback.find({"event_id": {"$in": event_ids}}).sort("created_at", -1)
    else:
        cursor = db.feedback.find().sort("created_at", -1)
        
    results = []
    for doc in cursor:
        doc["id"] = str(doc["_id"])
        results.append(FeedbackResponse(**doc))
    return results

@router.get("/api/feedback/{feedback_id}", response_model=FeedbackResponse)
async def get_single_feedback(feedback_id: str, current_user: UserResponse = Depends(get_current_user)):
    if not ObjectId.is_valid(feedback_id):
        raise HTTPException(status_code=400, detail="Invalid feedback ID")
        
    doc = db.feedback.find_one({"_id": ObjectId(feedback_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Feedback not found")
        
    if current_user.role == "student":
        if doc["student_id"] != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized")
    elif current_user.role == "committee_admin":
        event = db.events.find_one({"_id": ObjectId(doc["event_id"])})
        if not event or str(event.get("committee_id")) != str(current_user.committee_id):
            raise HTTPException(status_code=403, detail="Not authorized")
            
    doc["id"] = str(doc["_id"])
    return FeedbackResponse(**doc)

@router.put("/api/feedback/{feedback_id}", response_model=FeedbackResponse)
async def update_feedback(feedback_id: str, data: FeedbackUpdate, current_user: UserResponse = Depends(get_current_user)):
    if not ObjectId.is_valid(feedback_id):
        raise HTTPException(status_code=400, detail="Invalid feedback ID")
        
    doc = db.feedback.find_one({"_id": ObjectId(feedback_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Feedback not found")
        
    if current_user.role == "student":
        if doc["student_id"] != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to modify another student's feedback")
    else:
        raise HTTPException(status_code=403, detail="Only the student can update their feedback")
        
    now = datetime.now(timezone.utc)
    db.feedback.update_one(
        {"_id": ObjectId(feedback_id)},
        {"$set": {
            "rating": data.rating,
            "comment": data.comment,
            "updated_at": now
        }}
    )
    
    doc = db.feedback.find_one({"_id": ObjectId(feedback_id)})
    doc["id"] = str(doc["_id"])
    return FeedbackResponse(**doc)


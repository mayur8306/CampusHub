from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from bson import ObjectId
from database import db
from schemas.event import EventCreate, EventUpdate, EventResponse, EventStatus
from schemas.user import UserResponse
from middleware.auth import get_current_user_optional, get_current_user
from middleware.permissions import require_committee_admin
from datetime import datetime, timezone
from typing import Optional, List
import os
import uuid

router = APIRouter(prefix="/api/events", tags=["events"])

def get_committee_details(committee_id: str):
    if not committee_id or not ObjectId.is_valid(committee_id):
        return None, None
    committee = db.committees.find_one({"_id": ObjectId(committee_id)})
    if committee:
        return committee.get("name"), committee.get("code")
    return None, None

def format_event_response(event_doc) -> EventResponse:
    c_name, c_code = get_committee_details(event_doc.get("committee_id"))
    return EventResponse(
        id=str(event_doc["_id"]),
        title=event_doc["title"],
        description=event_doc["description"],
        committee_id=event_doc["committee_id"],
        committee_name=c_name,
        committee_code=c_code,
        created_by=event_doc["created_by"],
        start_date=event_doc.get("start_date", event_doc.get("event_date", "")),
        end_date=event_doc.get("end_date", event_doc.get("event_date", "")),
        event_date=event_doc.get("event_date"),
        start_time=event_doc["start_time"],
        end_time=event_doc["end_time"],
        venue=event_doc["venue"],
        event_type=event_doc["event_type"],
        poster_url=event_doc.get("poster_url"),
        website_url=event_doc.get("website_url"),
        additional_info=event_doc.get("additional_info"),
        registration_required=event_doc.get("registration_required", False),
        registration_deadline=event_doc.get("registration_deadline"),
        max_participants=event_doc.get("max_participants"),
        status=event_doc["status"],
        created_at=event_doc["created_at"],
        updated_at=event_doc["updated_at"]
    )

@router.get("", response_model=List[EventResponse])
async def get_events(
    committee_code: Optional[str] = None,
    event_type: Optional[str] = None,
    status: Optional[str] = None,
    current_user: UserResponse = Depends(get_current_user_optional)
):
    query = {}
    
    # Handle committee filtering
    if committee_code:
        committee = db.committees.find_one({"code": committee_code})
        if committee:
            query["committee_id"] = str(committee["_id"])
        else:
            return [] # No such committee
            
    if event_type:
        query["event_type"] = event_type

    # Handle status visibility
    is_super = current_user and current_user.role == "super_admin"
    is_committee_admin = current_user and current_user.role == "committee_admin"
    
    if is_super:
        if status:
            query["status"] = status
    elif is_committee_admin:
        # Committee admin strictly only sees their own committee's events
        cid_query = [current_user.committee_id, ObjectId(current_user.committee_id)] if ObjectId.is_valid(current_user.committee_id) else [current_user.committee_id]
        if "committee_id" in query:
            if str(query["committee_id"]) != str(current_user.committee_id):
                raise HTTPException(status_code=403, detail="Not authorized to access events for another committee")
        query["committee_id"] = {"$in": cid_query}
        if status:
            query["status"] = status
    else:
        # Student or public
        query["status"] = "published"
        
    events_cursor = db.events.find(query).sort("created_at", -1)
    return [format_event_response(ev) for ev in events_cursor]

@router.get("/{event_id}", response_model=EventResponse)
async def get_event(event_id: str, current_user: UserResponse = Depends(get_current_user_optional)):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=400, detail="Invalid event ID")
        
    event = db.events.find_one({"_id": ObjectId(event_id)})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
        
    is_super = current_user and current_user.role == "super_admin"
    is_committee_admin = current_user and current_user.role == "committee_admin"
    
    if event["status"] != "published":
        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required to view this event")
        if current_user.role == "student":
            # Check if student is registered for this event
            reg = db.registrations.find_one({"event_id": event_id, "student_id": current_user.id})
            if not reg:
                raise HTTPException(status_code=403, detail="You do not have permission to view this event")
        elif not is_super and not (is_committee_admin and current_user.committee_id == event["committee_id"]):
            raise HTTPException(status_code=403, detail="You do not have permission to view this event")
            
    return format_event_response(event)

@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(event_data: EventCreate, current_user: UserResponse = Depends(require_committee_admin)):
    target_committee_id = None
    
    if current_user.role == "super_admin":
        if not event_data.committee_code:
            raise HTTPException(status_code=400, detail="committee_code is required for super_admin")
        committee = db.committees.find_one({"code": event_data.committee_code})
        if not committee:
            raise HTTPException(status_code=404, detail="Committee not found")
        target_committee_id = str(committee["_id"])
    else:
        target_committee_id = current_user.committee_id
        
    committee = db.committees.find_one({"_id": ObjectId(target_committee_id)})
    if not committee or not committee.get("is_active", True):
        raise HTTPException(status_code=400, detail="Invalid or inactive committee")
        
    # Validation logic
    try:
        s_date_str = event_data.start_date
        e_date_str = event_data.end_date
        
        start_datetime = datetime.fromisoformat(f"{s_date_str}T{event_data.start_time}:00")
        end_datetime = datetime.fromisoformat(f"{e_date_str}T{event_data.end_time}:00")
        
        if start_datetime >= end_datetime:
            raise HTTPException(status_code=400, detail="Start date/time must be before end date/time")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date/time format")
        
    if event_data.registration_deadline:
        try:
            deadline_date = datetime.fromisoformat(event_data.registration_deadline.replace("Z", "+00:00")).replace(tzinfo=None)
            if deadline_date > start_datetime:
                raise HTTPException(status_code=400, detail="Registration deadline cannot be after the start date/time")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid registration_deadline format")

    new_event = {
        "title": event_data.title,
        "description": event_data.description,
        "committee_id": target_committee_id,
        "created_by": current_user.id,
        "start_date": event_data.start_date,
        "end_date": event_data.end_date,
        "event_date": event_data.start_date, # Fallback
        "start_time": event_data.start_time,
        "end_time": event_data.end_time,
        "venue": event_data.venue,
        "event_type": event_data.event_type.value,
        "poster_url": event_data.poster_url,
        "website_url": event_data.website_url,
        "additional_info": event_data.additional_info,
        "registration_required": event_data.registration_required,
        "registration_deadline": event_data.registration_deadline,
        "max_participants": event_data.max_participants,
        "status": event_data.status.value,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    }
    
    result = db.events.insert_one(new_event)
    new_event["_id"] = result.inserted_id
    
    return format_event_response(new_event)

@router.put("/{event_id}", response_model=EventResponse)
async def update_event(event_id: str, update_data: EventUpdate, current_user: UserResponse = Depends(require_committee_admin)):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=400, detail="Invalid event ID")
        
    event = db.events.find_one({"_id": ObjectId(event_id)})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
        
    if current_user.role == "committee_admin" and str(event.get("committee_id")) != str(current_user.committee_id):
        raise HTTPException(status_code=403, detail="You do not have permission to update this event")
        
    update_dict = update_data.model_dump(exclude_unset=True)
    if not update_dict:
        return format_event_response(event)
        
    if "event_type" in update_dict and update_dict["event_type"]:
        update_dict["event_type"] = update_dict["event_type"].value
    if "status" in update_dict and update_dict["status"]:
        update_dict["status"] = update_dict["status"].value
        
    # Validate combined date/time logic
    s_date_str = update_dict.get("start_date", event.get("start_date", event.get("event_date")))
    e_date_str = update_dict.get("end_date", event.get("end_date", event.get("event_date")))
    st_time_str = update_dict.get("start_time", event.get("start_time"))
    ed_time_str = update_dict.get("end_time", event.get("end_time"))
    
    start_datetime = None
    if s_date_str and e_date_str and st_time_str and ed_time_str:
        try:
            start_datetime = datetime.fromisoformat(f"{s_date_str}T{st_time_str}:00")
            end_datetime = datetime.fromisoformat(f"{e_date_str}T{ed_time_str}:00")
            if start_datetime >= end_datetime:
                raise HTTPException(status_code=400, detail="Start date/time must be before end date/time")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date or time format")
            
    deadline_str = update_dict.get("registration_deadline", event.get("registration_deadline"))
    if deadline_str and start_datetime:
        try:
            deadline_date = datetime.fromisoformat(deadline_str.replace("Z", "+00:00")).replace(tzinfo=None)
            if deadline_date > start_datetime:
                raise HTTPException(status_code=400, detail="Registration deadline cannot be after the start date/time")
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid registration_deadline format")

    update_dict["updated_at"] = datetime.now(timezone.utc)
    
    db.events.update_one(
        {"_id": ObjectId(event_id)},
        {"$set": update_dict}
    )
    
    updated_event = db.events.find_one({"_id": ObjectId(event_id)})
    return format_event_response(updated_event)

@router.delete("/{event_id}", response_model=EventResponse)
async def delete_event(event_id: str, current_user: UserResponse = Depends(require_committee_admin)):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=400, detail="Invalid event ID")
        
    event = db.events.find_one({"_id": ObjectId(event_id)})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
        
    if current_user.role == "committee_admin" and str(event.get("committee_id")) != str(current_user.committee_id):
        raise HTTPException(status_code=403, detail="You do not have permission to delete this event")
        
    db.events.update_one(
        {"_id": ObjectId(event_id)},
        {"$set": {"status": EventStatus.cancelled.value, "updated_at": datetime.now(timezone.utc)}}
    )
    
    updated_event = db.events.find_one({"_id": ObjectId(event_id)})
    return format_event_response(updated_event)



POSTER_DIR = os.path.join(os.path.dirname(__file__), '..', 'static', 'posters')
try:
    os.makedirs(POSTER_DIR, exist_ok=True)
except OSError:
    pass

@router.post('/upload-poster')
async def upload_poster(file: UploadFile = File(...), current_user: UserResponse = Depends(require_committee_admin)):
    allowed_types = ['image/jpeg', 'image/png', 'image/webp']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail='Invalid file type. Only JPEG, PNG, and WebP are allowed.')
        
    ext = file.filename.split('.')[-1].lower() if '.' in file.filename else 'jpg'
    new_filename = f'{uuid.uuid4().hex}.{ext}'
    file_path = os.path.join(POSTER_DIR, new_filename)
    
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail='File too large (max 5MB)')
        
    try:
        import cloudinary
        import cloudinary.uploader
        
        # Configure cloudinary if env vars are present
        cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME")
        api_key = os.getenv("CLOUDINARY_API_KEY")
        api_secret = os.getenv("CLOUDINARY_API_SECRET")
        
        if not cloud_name or not api_key or not api_secret:
            raise Exception("Cloudinary credentials not configured")
            
        cloudinary.config(
            cloud_name=cloud_name,
            api_key=api_key,
            api_secret=api_secret
        )
        
        # Upload from memory (content is bytes)
        upload_result = cloudinary.uploader.upload(content, folder="campushub/posters")
        return {'poster_url': upload_result.get('secure_url')}
    except Exception as e:
        # Fallback to local storage if Cloudinary fails/is not configured and not on Vercel
        try:
            with open(file_path, 'wb') as f_out:
                f_out.write(content)
            return {'poster_url': f'/static/posters/{new_filename}'}
        except OSError:
            raise HTTPException(status_code=500, detail="Cloudinary not configured and local filesystem is read-only")

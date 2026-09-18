from fastapi import APIRouter, Depends, HTTPException, status
from bson import ObjectId
from database import db
from middleware.permissions import require_committee_admin
from middleware.auth import get_current_user
from schemas.user import UserResponse
from schemas.announcement import AnnouncementCreate, AnnouncementUpdate, AnnouncementStatusUpdate, AnnouncementResponse
from datetime import datetime, timezone
import uuid

router = APIRouter(tags=["announcements"])

try:
    db.announcements.create_index("status")
    db.announcements.create_index("committee_id")
    db.announcements.create_index("created_at")
except Exception:
    pass

def _get_committee_name(committee_id):
    if not committee_id:
        return "Global"
    c = db.committees.find_one({"_id": ObjectId(committee_id)})
    return c["name"] if c else "Unknown"

@router.post("/api/announcements", response_model=AnnouncementResponse)
async def create_announcement(data: AnnouncementCreate, current_user: UserResponse = Depends(get_current_user)):
    if current_user.role == "student":
        raise HTTPException(status_code=403, detail="Students cannot create announcements")

    if current_user.role == "committee_admin":
        if data.committee_id is None:
            raise HTTPException(status_code=403, detail="Committee admins cannot create global announcements")
        if data.committee_id != current_user.committee_id:
            raise HTTPException(status_code=403, detail="Not authorized to create announcements for this committee")
    elif current_user.role == "super_admin":
        # Super admin can create global or committee announcements
        pass

    now = datetime.now(timezone.utc)
    
    doc = {
        "title": data.title,
        "content": data.content,
        "committee_id": data.committee_id,
        "created_by": current_user.id,
        "created_by_name": current_user.name,
        "created_at": now,
        "updated_at": now,
        "published_at": now if data.status == "published" else None,
        "status": data.status,
        "priority": data.priority
    }
    
    result = db.announcements.insert_one(doc)
    doc["_id"] = result.inserted_id
    doc["id"] = str(doc["_id"])
    doc["committee_name"] = _get_committee_name(doc["committee_id"])
    return AnnouncementResponse(**doc)

@router.get("/api/announcements", response_model=list[AnnouncementResponse])
async def get_announcements(current_user: UserResponse = Depends(get_current_user)):
    if current_user.role == "super_admin":
        query = {"status": {"$ne": "archived"}} # Maybe show archived too? We'll just show all non-archived by default, or all? Let's just return all for super admin, we can filter in frontend
        query = {}
    elif current_user.role == "committee_admin":
        cid_query = [current_user.committee_id, ObjectId(current_user.committee_id)] if ObjectId.is_valid(current_user.committee_id) else [current_user.committee_id]
        query = {"committee_id": {"$in": cid_query}}
    else:
        # Student
        regs = list(db.registrations.find({"student_id": current_user.id, "status": "registered"}))
        event_ids = [r["event_id"] for r in regs]
        events = list(db.events.find({"_id": {"$in": [ObjectId(eid) for eid in event_ids if ObjectId.is_valid(eid)]}}))
        committee_ids = list(set([str(e["committee_id"]) for e in events if e.get("committee_id")]))
        
        or_cond = [{"committee_id": None}]
        if current_user.committee_id:
            or_cond.append({"committee_id": current_user.committee_id})
        for cid in committee_ids:
            or_cond.append({"committee_id": cid})
            
        query = {
            "status": "published",
            "$or": or_cond
        }

    cursor = db.announcements.find(query).sort("created_at", -1)
    results = []
    for doc in cursor:
        doc["id"] = str(doc["_id"])
        doc["committee_name"] = _get_committee_name(doc["committee_id"])
        if "created_by_name" not in doc:
            doc["created_by_name"] = "Admin"
        results.append(AnnouncementResponse(**doc))
    return results

@router.get("/api/announcements/{announcement_id}", response_model=AnnouncementResponse)
async def get_announcement(announcement_id: str, current_user: UserResponse = Depends(get_current_user)):
    if not ObjectId.is_valid(announcement_id):
        raise HTTPException(status_code=400, detail="Invalid announcement ID")
        
    ann = db.announcements.find_one({"_id": ObjectId(announcement_id)})
    if not ann:
        raise HTTPException(status_code=404, detail="Announcement not found")
        
    if current_user.role == "student":
        if ann["status"] != "published":
            raise HTTPException(status_code=403, detail="Not authorized to view this announcement")
        # Let them read any published announcement if they hit it directly, or strictly enforce? 
        # For simplicity, if it's published, they can read it.
    elif current_user.role == "committee_admin":
        if ann.get("committee_id") is not None and str(ann.get("committee_id")) != str(current_user.committee_id):
            raise HTTPException(status_code=403, detail="Not authorized to view this announcement")
            
    ann["id"] = str(ann["_id"])
    ann["committee_name"] = _get_committee_name(ann["committee_id"])
    if "created_by_name" not in ann:
        ann["created_by_name"] = "Admin"
    return AnnouncementResponse(**ann)

@router.put("/api/announcements/{announcement_id}", response_model=AnnouncementResponse)
async def update_announcement(announcement_id: str, data: AnnouncementUpdate, current_user: UserResponse = Depends(get_current_user)):
    if current_user.role == "student":
        raise HTTPException(status_code=403, detail="Students cannot edit announcements")
        
    if not ObjectId.is_valid(announcement_id):
        raise HTTPException(status_code=400, detail="Invalid announcement ID")
        
    ann = db.announcements.find_one({"_id": ObjectId(announcement_id)})
    if not ann:
        raise HTTPException(status_code=404, detail="Announcement not found")
        
    if current_user.role == "committee_admin":
        if str(ann.get("committee_id")) != str(current_user.committee_id):
            raise HTTPException(status_code=403, detail="Not authorized to edit this announcement")
            
    update_data = {"updated_at": datetime.now(timezone.utc)}
    if data.title is not None: update_data["title"] = data.title
    if data.content is not None: update_data["content"] = data.content
    if data.priority is not None: update_data["priority"] = data.priority
    if data.status is not None: 
        update_data["status"] = data.status
        if data.status == "published" and ann.get("status") != "published":
            update_data["published_at"] = datetime.now(timezone.utc)
            
    db.announcements.update_one({"_id": ObjectId(announcement_id)}, {"$set": update_data})
    
    updated_ann = db.announcements.find_one({"_id": ObjectId(announcement_id)})
    updated_ann["id"] = str(updated_ann["_id"])
    updated_ann["committee_name"] = _get_committee_name(updated_ann["committee_id"])
    if "created_by_name" not in updated_ann:
        updated_ann["created_by_name"] = "Admin"
    return AnnouncementResponse(**updated_ann)

@router.patch("/api/announcements/{announcement_id}/status", response_model=AnnouncementResponse)
async def update_announcement_status(announcement_id: str, data: AnnouncementStatusUpdate, current_user: UserResponse = Depends(get_current_user)):
    if current_user.role == "student":
        raise HTTPException(status_code=403, detail="Students cannot edit announcements")
        
    if not ObjectId.is_valid(announcement_id):
        raise HTTPException(status_code=400, detail="Invalid announcement ID")
        
    ann = db.announcements.find_one({"_id": ObjectId(announcement_id)})
    if not ann:
        raise HTTPException(status_code=404, detail="Announcement not found")
        
    if current_user.role == "committee_admin":
        if str(ann.get("committee_id")) != str(current_user.committee_id):
            raise HTTPException(status_code=403, detail="Not authorized to edit this announcement")
            
    update_data = {
        "status": data.status,
        "updated_at": datetime.now(timezone.utc)
    }
    if data.status == "published" and ann.get("status") != "published":
        update_data["published_at"] = datetime.now(timezone.utc)
        
    db.announcements.update_one({"_id": ObjectId(announcement_id)}, {"$set": update_data})
    
    updated_ann = db.announcements.find_one({"_id": ObjectId(announcement_id)})
    updated_ann["id"] = str(updated_ann["_id"])
    updated_ann["committee_name"] = _get_committee_name(updated_ann["committee_id"])
    if "created_by_name" not in updated_ann:
        updated_ann["created_by_name"] = "Admin"
    return AnnouncementResponse(**updated_ann)

@router.delete("/api/announcements/{announcement_id}")
async def delete_announcement(announcement_id: str, current_user: UserResponse = Depends(get_current_user)):
    if current_user.role == "student":
        raise HTTPException(status_code=403, detail="Students cannot delete announcements")
        
    if not ObjectId.is_valid(announcement_id):
        raise HTTPException(status_code=400, detail="Invalid announcement ID")
        
    ann = db.announcements.find_one({"_id": ObjectId(announcement_id)})
    if not ann:
        raise HTTPException(status_code=404, detail="Announcement not found")
        
    if current_user.role == "committee_admin":
        if str(ann.get("committee_id")) != str(current_user.committee_id):
            raise HTTPException(status_code=403, detail="Not authorized to delete this announcement")
            
    # Soft delete
    db.announcements.update_one({"_id": ObjectId(announcement_id)}, {"$set": {"status": "archived", "updated_at": datetime.now(timezone.utc)}})
    return {"success": True}


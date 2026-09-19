from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from bson import ObjectId
from database import db
from middleware.permissions import require_committee_admin
from middleware.auth import get_current_user
from schemas.user import UserResponse
from schemas.gallery import GalleryResponse
from datetime import datetime, timezone
import os
import uuid

router = APIRouter(tags=["gallery"])

GALLERY_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "gallery")
try:
    os.makedirs(GALLERY_DIR, exist_ok=True)
except OSError:
    pass


MAX_FILE_SIZE = 5 * 1024 * 1024 # 5 MB
ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp"]

def verify_event_access(event_id: str, current_user: UserResponse, action="view"):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=400, detail="Invalid event ID")
        
    event = db.events.find_one({"_id": ObjectId(event_id)})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
        
    if action == "upload":
        if current_user.role == "student":
            raise HTTPException(status_code=403, detail="Students cannot upload photos")
        if current_user.role == "committee_admin":
            if str(event.get("committee_id")) != str(current_user.committee_id):
                raise HTTPException(status_code=403, detail="Not authorized to upload to this committee's event")
                
    elif action == "view":
        if current_user.role == "student":
            if event["status"] != "published":
                raise HTTPException(status_code=403, detail="Not authorized to view this event's gallery")
        elif current_user.role == "committee_admin":
            if str(event.get("committee_id")) != str(current_user.committee_id):
                raise HTTPException(status_code=403, detail="Not authorized to view this committee's event gallery")
                
    return event

@router.post("/api/events/{event_id}/gallery", response_model=GalleryResponse)
async def upload_photo(
    event_id: str,
    file: UploadFile = File(...),
    caption: str = Form(None),
    current_user: UserResponse = Depends(get_current_user)
):
    event = verify_event_access(event_id, current_user, action="upload")
    
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported file type. Only JPG, PNG, WEBP allowed.")
        
    file.file.seek(0, os.SEEK_END)
    size = file.file.tell()
    if size == 0:
        raise HTTPException(status_code=400, detail="Empty file upload rejected")
    if size > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large. Max 5MB allowed.")
    file.file.seek(0)
    
    if caption and len(caption) > 200:
        raise HTTPException(status_code=400, detail="Caption too long (max 200 chars)")
        
    ext = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
    safe_filename = f"{uuid.uuid4().hex}.{ext}"
    file_path = os.path.join(GALLERY_DIR, safe_filename)
    
    file_bytes = file.file.read()
    try:
        import cloudinary
        import cloudinary.uploader
        
        cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME")
        api_key = os.getenv("CLOUDINARY_API_KEY")
        api_secret = os.getenv("CLOUDINARY_API_SECRET")
        
        if not cloud_name or not api_key or not api_secret:
            raise Exception("Cloudinary credentials not configured")
            
        cloudinary.config(cloud_name=cloud_name, api_key=api_key, api_secret=api_secret)
        upload_result = cloudinary.uploader.upload(file_bytes, folder="campushub/gallery")
        final_url = upload_result.get('secure_url')
    except Exception as e:
        try:
            with open(file_path, "wb") as f:
                f.write(file_bytes)
            final_url = f"/static/gallery/{safe_filename}"
        except OSError:
            raise HTTPException(status_code=500, detail="Cloudinary not configured and local filesystem is read-only")
            
    committee = db.committees.find_one({"_id": ObjectId(event["committee_id"])})
    committee_name = committee["name"] if committee else "Unknown"
        
    now = datetime.now(timezone.utc)
    doc = {
        "event_id": event_id,
        "committee_id": str(event["committee_id"]),
        "committee_name": committee_name,
        "uploaded_by": current_user.id,
        "uploaded_by_name": current_user.name,
        "filename": safe_filename,
        "file_path": final_url,
        "caption": caption,
        "uploaded_at": now,
        "status": "active"
    }
    
    result = db.gallery.insert_one(doc)
    doc["_id"] = result.inserted_id
    doc["id"] = str(doc["_id"])
    
    return GalleryResponse(**doc)

@router.get("/api/events/{event_id}/gallery", response_model=list[GalleryResponse])
async def get_event_gallery(event_id: str, current_user: UserResponse = Depends(get_current_user)):
    verify_event_access(event_id, current_user, action="view")
    
    cursor = db.gallery.find({"event_id": event_id, "status": "active"}).sort("uploaded_at", -1)
    results = []
    for doc in cursor:
        doc["id"] = str(doc["_id"])
        results.append(GalleryResponse(**doc))
    return results

@router.get("/api/gallery", response_model=list[GalleryResponse])
async def get_all_gallery(current_user: UserResponse = Depends(get_current_user)):
    if current_user.role == "super_admin":
        query = {"status": "active"}
    elif current_user.role == "committee_admin":
        cid_query = [current_user.committee_id, ObjectId(current_user.committee_id)] if ObjectId.is_valid(current_user.committee_id) else [current_user.committee_id]
        query = {"status": "active", "committee_id": {"$in": cid_query}}
    else:
        # Students: all active photos of published events
        published_events = list(db.events.find({"status": "published"}))
        event_ids = [str(e["_id"]) for e in published_events]
        query = {"status": "active", "event_id": {"$in": event_ids}}
        
    cursor = db.gallery.find(query).sort("uploaded_at", -1)
    results = []
    for doc in cursor:
        doc["id"] = str(doc["_id"])
        results.append(GalleryResponse(**doc))
    return results

@router.delete("/api/gallery/{gallery_id}")
async def delete_photo(gallery_id: str, current_user: UserResponse = Depends(get_current_user)):
    if current_user.role == "student":
        raise HTTPException(status_code=403, detail="Students cannot delete photos")
        
    if not ObjectId.is_valid(gallery_id):
        raise HTTPException(status_code=400, detail="Invalid gallery ID")
        
    photo = db.gallery.find_one({"_id": ObjectId(gallery_id)})
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
        
    if current_user.role == "committee_admin":
        if str(photo.get("committee_id")) != str(current_user.committee_id):
            raise HTTPException(status_code=403, detail="Not authorized to delete this photo")
            
    # Soft delete
    db.gallery.update_one({"_id": ObjectId(gallery_id)}, {"$set": {"status": "archived"}})
    return {"success": True}

@router.get("/api/gallery/{gallery_id}", response_model=GalleryResponse)
async def get_single_photo(gallery_id: str, current_user: UserResponse = Depends(get_current_user)):
    if not ObjectId.is_valid(gallery_id):
        raise HTTPException(status_code=400, detail="Invalid gallery ID")
        
    photo = db.gallery.find_one({"_id": ObjectId(gallery_id)})
    if not photo or photo["status"] != "active":
        raise HTTPException(status_code=404, detail="Photo not found")
        
    verify_event_access(photo["event_id"], current_user, action="view")
    
    photo["id"] = str(photo["_id"])
    return GalleryResponse(**photo)


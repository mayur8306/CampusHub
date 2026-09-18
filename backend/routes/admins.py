from fastapi import APIRouter, Depends, HTTPException, status
from bson import ObjectId
from database import db
from schemas.admin import AdminCreate, AdminUpdate, AdminStatusUpdate, AdminResponse
from schemas.user import UserResponse
from middleware.permissions import require_super_admin
from services.auth_service import get_password_hash
from datetime import datetime, timezone

router = APIRouter(prefix="/api/admins", tags=["admins"])

def get_committee_details(committee_id: str):
    if not committee_id or not ObjectId.is_valid(committee_id):
        return None, None
    committee = db.committees.find_one({"_id": ObjectId(committee_id)})
    if committee:
        return committee.get("name"), committee.get("code")
    return None, None

def format_admin_response(user_doc) -> AdminResponse:
    c_name, c_code = get_committee_details(user_doc.get("committee_id"))
    return AdminResponse(
        id=str(user_doc["_id"]),
        name=user_doc["name"],
        email=user_doc["email"],
        role=user_doc["role"],
        committee_id=user_doc.get("committee_id"),
        committee_name=c_name,
        committee_code=c_code,
        is_active=user_doc.get("is_active", True),
        created_at=user_doc.get("created_at"),
        updated_at=user_doc.get("updated_at")
    )

@router.get("", response_model=list[AdminResponse])
async def get_admins(current_user: UserResponse = Depends(require_super_admin)):
    admins_cursor = db.users.find({"role": "committee_admin"})
    return [format_admin_response(admin) for admin in admins_cursor]

@router.get("/{admin_id}", response_model=AdminResponse)
async def get_admin(admin_id: str, current_user: UserResponse = Depends(require_super_admin)):
    if not ObjectId.is_valid(admin_id):
        raise HTTPException(status_code=400, detail="Invalid admin ID")
        
    admin_user = db.users.find_one({"_id": ObjectId(admin_id), "role": "committee_admin"})
    if not admin_user:
        raise HTTPException(status_code=404, detail="Committee admin not found")
        
    return format_admin_response(admin_user)

@router.post("", response_model=AdminResponse, status_code=status.HTTP_201_CREATED)
async def create_admin(admin_data: AdminCreate, current_user: UserResponse = Depends(require_super_admin)):
    if db.users.find_one({"email": admin_data.email}):
        raise HTTPException(status_code=409, detail="Email already registered")
        
    if not ObjectId.is_valid(admin_data.committee_id):
        raise HTTPException(status_code=400, detail="Invalid committee ID")
        
    committee = db.committees.find_one({"_id": ObjectId(admin_data.committee_id)})
    if not committee:
        raise HTTPException(status_code=404, detail="Committee not found")
    if not committee.get("is_active", True):
        raise HTTPException(status_code=400, detail="Cannot assign to an inactive committee")
        
    new_admin = {
        "name": admin_data.name,
        "email": admin_data.email,
        "password_hash": get_password_hash(admin_data.password),
        "role": "committee_admin",
        "committee_id": admin_data.committee_id,
        "is_active": True,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    }
    
    result = db.users.insert_one(new_admin)
    new_admin["_id"] = result.inserted_id
    
    return format_admin_response(new_admin)

@router.put("/{admin_id}", response_model=AdminResponse)
async def update_admin(admin_id: str, update_data: AdminUpdate, current_user: UserResponse = Depends(require_super_admin)):
    if not ObjectId.is_valid(admin_id):
        raise HTTPException(status_code=400, detail="Invalid admin ID")
        
    target_admin = db.users.find_one({"_id": ObjectId(admin_id), "role": "committee_admin"})
    if not target_admin:
        raise HTTPException(status_code=404, detail="Committee admin not found")
        
    update_dict = update_data.model_dump(exclude_unset=True)
    if not update_dict:
        raise HTTPException(status_code=400, detail="No fields to update")
        
    if "email" in update_dict:
        existing_user = db.users.find_one({"email": update_dict["email"]})
        if existing_user and str(existing_user["_id"]) != admin_id:
            raise HTTPException(status_code=409, detail="Email already in use")
            
    if "committee_id" in update_dict:
        if not ObjectId.is_valid(update_dict["committee_id"]):
            raise HTTPException(status_code=400, detail="Invalid committee ID")
        committee = db.committees.find_one({"_id": ObjectId(update_dict["committee_id"])})
        if not committee:
            raise HTTPException(status_code=404, detail="Committee not found")
        if not committee.get("is_active", True):
            raise HTTPException(status_code=400, detail="Cannot assign to an inactive committee")
            
    update_dict["updated_at"] = datetime.now(timezone.utc)
    
    db.users.update_one(
        {"_id": ObjectId(admin_id)},
        {"$set": update_dict}
    )
    
    updated_admin = db.users.find_one({"_id": ObjectId(admin_id)})
    return format_admin_response(updated_admin)

@router.patch("/{admin_id}/status", response_model=AdminResponse)
async def update_admin_status(admin_id: str, status_data: AdminStatusUpdate, current_user: UserResponse = Depends(require_super_admin)):
    if not ObjectId.is_valid(admin_id):
        raise HTTPException(status_code=400, detail="Invalid admin ID")
        
    # Prevent deactivating super admins through this endpoint
    target_admin = db.users.find_one({"_id": ObjectId(admin_id)})
    if not target_admin:
        raise HTTPException(status_code=404, detail="User not found")
    if target_admin.get("role") == "super_admin":
        raise HTTPException(status_code=403, detail="Cannot change status of a super_admin through this endpoint")
        
    db.users.update_one(
        {"_id": ObjectId(admin_id)},
        {"$set": {"is_active": status_data.is_active, "updated_at": datetime.now(timezone.utc)}}
    )
    
    updated_admin = db.users.find_one({"_id": ObjectId(admin_id)})
    return format_admin_response(updated_admin)

@router.delete("/{admin_id}", response_model=AdminResponse)
async def delete_admin(admin_id: str, current_user: UserResponse = Depends(require_super_admin)):
    # Soft delete
    return await update_admin_status(admin_id, AdminStatusUpdate(is_active=False), current_user)


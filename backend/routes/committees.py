from fastapi import APIRouter, Depends, HTTPException, status
from bson import ObjectId
from database import db
from schemas.committee import CommitteeCreate, CommitteeUpdate, CommitteeStatusUpdate, CommitteeResponse
from schemas.user import UserResponse
from middleware.auth import get_current_user, get_current_user_optional
from middleware.permissions import require_super_admin
from datetime import datetime, timezone

router = APIRouter(prefix="/api/committees", tags=["committees"])

def check_committee_access(committee_id: str, current_user: UserResponse):
    if not current_user:
        return # Public access is handled per-route where we only allow viewing if active
    if current_user.role == "super_admin":
        return
    if current_user.role == "committee_admin" and current_user.committee_id != committee_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this committee's resources"
        )
    # student role is allowed to view, but only active ones handled below

@router.get("", response_model=list[CommitteeResponse])
async def get_committees(current_user: UserResponse = Depends(get_current_user_optional)):
    query = {}
    
    if not current_user or current_user.role == "student":
        query["is_active"] = True
    elif current_user.role == "committee_admin":
        # Committee admin sees only their own
        if current_user.committee_id:
            query["_id"] = ObjectId(current_user.committee_id)
        else:
            return []
    # super_admin sees all
    
    committees_cursor = db.committees.find(query)
    committees = []
    for c in committees_cursor:
        c["id"] = str(c.pop("_id"))
        committees.append(c)
    return committees

@router.get("/{committee_id}", response_model=CommitteeResponse)
async def get_committee(committee_id: str, current_user: UserResponse = Depends(get_current_user_optional)):
    if not ObjectId.is_valid(committee_id):
        raise HTTPException(status_code=400, detail="Invalid committee ID")
        
    committee = db.committees.find_one({"_id": ObjectId(committee_id)})
    if not committee:
        raise HTTPException(status_code=404, detail="Committee not found")
        
    # Isolation checks
    check_committee_access(committee_id, current_user)
    
    if not current_user or current_user.role == "student":
        if not committee.get("is_active"):
            raise HTTPException(status_code=403, detail="Committee is inactive")
            
    committee["id"] = str(committee.pop("_id"))
    return committee

@router.post("", response_model=CommitteeResponse)
async def create_committee(committee_data: CommitteeCreate, current_user: UserResponse = Depends(require_super_admin)):
    if db.committees.find_one({"code": committee_data.code}):
        raise HTTPException(status_code=400, detail="Committee code must be unique")
        
    new_committee = committee_data.model_dump()
    new_committee["created_at"] = datetime.now(timezone.utc)
    new_committee["updated_at"] = datetime.now(timezone.utc)
    
    result = db.committees.insert_one(new_committee)
    new_committee["id"] = str(result.inserted_id)
    return new_committee

@router.put("/{committee_id}", response_model=CommitteeResponse)
async def update_committee(committee_id: str, update_data: CommitteeUpdate, current_user: UserResponse = Depends(require_super_admin)):
    if not ObjectId.is_valid(committee_id):
        raise HTTPException(status_code=400, detail="Invalid committee ID")
        
    update_dict = update_data.model_dump(exclude_unset=True)
    if not update_dict:
        raise HTTPException(status_code=400, detail="No fields to update")
        
    update_dict["updated_at"] = datetime.now(timezone.utc)
    
    result = db.committees.update_one(
        {"_id": ObjectId(committee_id)},
        {"$set": update_dict}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Committee not found")
        
    updated = db.committees.find_one({"_id": ObjectId(committee_id)})
    updated["id"] = str(updated.pop("_id"))
    return updated

@router.patch("/{committee_id}/status", response_model=CommitteeResponse)
async def update_committee_status(committee_id: str, status_data: CommitteeStatusUpdate, current_user: UserResponse = Depends(require_super_admin)):
    if not ObjectId.is_valid(committee_id):
        raise HTTPException(status_code=400, detail="Invalid committee ID")
        
    result = db.committees.update_one(
        {"_id": ObjectId(committee_id)},
        {"$set": {"is_active": status_data.is_active, "updated_at": datetime.now(timezone.utc)}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Committee not found")
        
    updated = db.committees.find_one({"_id": ObjectId(committee_id)})
    updated["id"] = str(updated.pop("_id"))
    return updated


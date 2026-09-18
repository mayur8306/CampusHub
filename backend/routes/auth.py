from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from bson import ObjectId
from database import db
from schemas.user import UserCreate, UserLogin, UserResponse, Token, UserProfileUpdate
from services.auth_service import get_password_hash, verify_password, create_access_token
from middleware.auth import get_current_user
from datetime import datetime, timezone

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.post("/register", response_model=UserResponse)
async def register(user_data: UserCreate):
    # Check if email already exists
    existing_user = db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
        
    # Create new user document
    new_user = {
        "name": user_data.name,
        "email": user_data.email,
        "password_hash": get_password_hash(user_data.password),
        "role": "student",  # Always 'student' for public registration
        "committee_id": None,
        "is_active": True,
        "prn": user_data.prn,
        "division": user_data.division,
        "year": user_data.year,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    }
    
    result = db.users.insert_one(new_user)
    
    return UserResponse(
        id=str(result.inserted_id),
        name=new_user["name"],
        email=new_user["email"],
        role=new_user["role"],
        committee_id=new_user["committee_id"],
        is_active=new_user["is_active"],
        prn=new_user.get("prn"),
        division=new_user.get("division"),
        year=new_user.get("year")
    )

@router.post("/login", response_model=Token)
async def login(user_data: UserLogin):
    user = db.users.find_one({"email": user_data.email})
    
    if not user or not verify_password(user_data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    if not user.get("is_active", True):
        raise HTTPException(status_code=400, detail="Inactive user")
        
    access_token = create_access_token(data={"sub": str(user["_id"]), "role": user["role"]})
    
    user_response = UserResponse(
        id=str(user["_id"]),
        name=user["name"],
        email=user["email"],
        role=user["role"],
        committee_id=user.get("committee_id"),
        is_active=user.get("is_active", True),
        prn=user.get("prn"),
        division=user.get("division"),
        year=user.get("year")
    )
    
    return {"access_token": access_token, "token_type": "bearer", "user": user_response}

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: UserResponse = Depends(get_current_user)):
    return current_user

@router.put("/profile", response_model=UserResponse)
@router.patch("/profile", response_model=UserResponse)
async def update_profile(profile_data: UserProfileUpdate, current_user: UserResponse = Depends(get_current_user)):
    if current_user.role != "student":
        raise HTTPException(status_code=403, detail="Only students can update their profile here")
    update_fields = {}
    if profile_data.name is not None:
        trimmed_name = profile_data.name.strip()
        if not trimmed_name:
            raise HTTPException(status_code=400, detail="Name cannot be empty")
        update_fields["name"] = trimmed_name
    if profile_data.prn is not None:
        update_fields["prn"] = profile_data.prn.strip()
    if profile_data.division is not None:
        update_fields["division"] = profile_data.division.strip()
    if profile_data.year is not None:
        update_fields["year"] = profile_data.year.strip()
        
    if update_fields:
        update_fields["updated_at"] = datetime.now(timezone.utc)
        db.users.update_one({"_id": ObjectId(current_user.id)}, {"$set": update_fields})
        
    updated_user = db.users.find_one({"_id": ObjectId(current_user.id)})
    return UserResponse(
        id=str(updated_user["_id"]),
        name=updated_user["name"],
        email=updated_user["email"],
        role=updated_user["role"],
        committee_id=updated_user.get("committee_id"),
        is_active=updated_user.get("is_active", True),
        prn=updated_user.get("prn"),
        division=updated_user.get("division"),
        year=updated_user.get("year")
    )

@router.post("/token", response_model=Token, include_in_schema=False)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    user = db.users.find_one({"email": form_data.username})
    
    if not user or not verify_password(form_data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    if not user.get("is_active", True):
        raise HTTPException(status_code=400, detail="Inactive user")
        
    access_token = create_access_token(data={"sub": str(user["_id"]), "role": user["role"]})
    
    user_response = UserResponse(
        id=str(user["_id"]),
        name=user["name"],
        email=user["email"],
        role=user["role"],
        committee_id=user.get("committee_id"),
        is_active=user.get("is_active", True),
        prn=user.get("prn"),
        division=user.get("division"),
        year=user.get("year")
    )
    
    return {"access_token": access_token, "token_type": "bearer", "user": user_response}

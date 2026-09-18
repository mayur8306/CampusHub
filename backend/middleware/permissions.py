from fastapi import Depends, HTTPException, status
from schemas.user import UserResponse
from middleware.auth import get_current_user

def require_role(allowed_roles: list[str]):
    def role_checker(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
        if current_user.role not in allowed_roles and current_user.role != "super_admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        return current_user
    return role_checker

require_student = require_role(["student"])
require_committee_admin = require_role(["committee_admin"])
require_super_admin = require_role(["super_admin"])

def require_committee_ownership(committee_id: str):
    def ownership_checker(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
        if current_user.role == "super_admin":
            return current_user
        if current_user.role == "committee_admin" and current_user.committee_id == committee_id:
            return current_user
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this committee's resources"
        )
    return ownership_checker


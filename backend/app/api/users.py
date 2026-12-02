from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from backend.app.core.database import get_db
from backend.app.core.security import require_role, hash_password
from backend.app.models.db_models import User, AuditLog
from backend.app.schemas.api_schemas import UserResponse, UserCreate, UserUpdate

router = APIRouter(prefix="/users", tags=["User Administration & Roles"])

VALID_ROLES = {"Admin", "Analyst"}


@router.get("", response_model=List[UserResponse])
def get_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    return db.query(User).order_by(User.id.asc()).all()


@router.post("", response_model=UserResponse)
def create_user(
    req: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    if req.role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role '{req.role}'. Must be 'Admin' or 'Analyst'.")

    existing = db.query(User).filter(User.email == req.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="User with this email already exists")

    new_user = User(
        email=req.email.strip(),
        hashed_password=hash_password(req.password),
        full_name=req.full_name.strip(),
        role=req.role,
        department=req.department,
        is_active=True,
    )
    db.add(new_user)

    db.add(AuditLog(
        user_email=current_user.email,
        action="USER_CREATED",
        entity=f"User: {new_user.email}",
        details=f"Created user with role {req.role}",
    ))
    db.commit()
    db.refresh(new_user)
    return new_user


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    req: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    other_active_admins = db.query(User).filter(User.id != user.id, User.role == "Admin", User.is_active == True).count()

    if req.role is not None:
        if req.role not in VALID_ROLES:
            raise HTTPException(status_code=400, detail=f"Invalid role '{req.role}'. Must be 'Admin' or 'Analyst'.")
        if user.id == current_user.id and req.role != "Admin":
            raise HTTPException(status_code=400, detail="Cannot remove your own Admin role")
        if user.role == "Admin" and user.is_active and req.role != "Admin" and other_active_admins == 0:
            raise HTTPException(status_code=400, detail="Cannot demote the last active Admin account")
        user.role = req.role

    if req.is_active is not None:
        if user.id == current_user.id and not req.is_active:
            raise HTTPException(status_code=400, detail="Cannot disable own account")
        if user.role == "Admin" and not req.is_active and other_active_admins == 0:
            raise HTTPException(status_code=400, detail="Cannot disable the last active Admin account")
        user.is_active = req.is_active

    if req.full_name is not None and req.full_name.strip():
        user.full_name = req.full_name.strip()
    if req.department is not None:
        user.department = req.department.strip()

    db.add(AuditLog(
        user_email=current_user.email,
        action="USER_UPDATED",
        entity=f"User: {user.email}",
        details=f"Updated role={user.role}, active={user.is_active}",
    ))
    db.commit()
    db.refresh(user)
    return user


@router.patch("/{user_id}/toggle-status")
def toggle_user_status(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"])),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot disable own account")
    other_active_admins = db.query(User).filter(User.id != user.id, User.role == "Admin", User.is_active == True).count()
    if user.role == "Admin" and user.is_active and other_active_admins == 0:
        raise HTTPException(status_code=400, detail="Cannot disable the last active Admin account")

    user.is_active = not user.is_active
    db.add(AuditLog(
        user_email=current_user.email,
        action="USER_STATUS_TOGGLED",
        entity=f"User: {user.email}",
        details=f"Set account active status to {user.is_active}",
    ))
    db.commit()
    return {"message": f"User status updated to {user.is_active}", "is_active": user.is_active}

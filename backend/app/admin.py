"""Admin routes (Phase 10)."""

from __future__ import annotations

import datetime
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from app.auth import current_user, get_db
from app.constants import (
    ADMIN_ROLES,
    SongStatus,
    UserRole,
    UserStatus,
    Visibility,
)
from app.db.models import Song, User

router = APIRouter(prefix="/admin", tags=["admin"])


def _require_admin(user: User, allowed_roles: set[str] | None = None) -> None:
    if user.role not in ADMIN_ROLES:
        raise HTTPException(status_code=403, detail={"error": "forbidden", "message": "Admin access required."})
    if allowed_roles and user.role not in allowed_roles and user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail={"error": "forbidden", "message": "Insufficient permissions."})


class UserAdminView(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: uuid.UUID
    email: str
    status: str
    role: str
    tier: str
    created_at: datetime.datetime


# --- User Admin ---

@router.get("/users", response_model=list[UserAdminView])
def list_users(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    user: User = Depends(current_user),
    db: DbSession = Depends(get_db),
) -> list[UserAdminView]:
    _require_admin(user, {UserRole.USER_ADMIN})
    users = db.scalars(select(User).order_by(User.created_at.desc()).offset(offset).limit(limit)).all()
    return [UserAdminView(id=u.id, email=u.email, status=u.status, role=u.role, tier=u.tier, created_at=u.created_at) for u in users]


@router.post("/users/{user_id}/block")
def block_user(
    user_id: uuid.UUID,
    user: User = Depends(current_user),
    db: DbSession = Depends(get_db),
) -> dict:
    _require_admin(user, {UserRole.USER_ADMIN})
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "User not found."})
    target.status = UserStatus.BLOCKED
    db.commit()
    return {"message": "User blocked."}


@router.post("/users/{user_id}/unblock")
def unblock_user(
    user_id: uuid.UUID,
    user: User = Depends(current_user),
    db: DbSession = Depends(get_db),
) -> dict:
    _require_admin(user, {UserRole.USER_ADMIN})
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "User not found."})
    target.status = UserStatus.ACTIVE
    db.commit()
    return {"message": "User unblocked."}


# --- Dashboard Stats ---

@router.get("/stats")
def get_stats(
    user: User = Depends(current_user),
    db: DbSession = Depends(get_db),
) -> dict:
    _require_admin(user)
    total_users = db.scalar(select(func.count(User.id))) or 0
    active_users = db.scalar(select(func.count(User.id)).where(User.status == UserStatus.ACTIVE)) or 0
    total_songs = db.scalar(select(func.count(Song.id)).where(Song.deleted_at.is_(None))) or 0
    public_songs = db.scalar(select(func.count(Song.id)).where(Song.visibility == Visibility.PUBLIC, Song.deleted_at.is_(None))) or 0
    ready_songs = db.scalar(select(func.count(Song.id)).where(Song.status == SongStatus.READY, Song.deleted_at.is_(None))) or 0
    processing_songs = db.scalar(select(func.count(Song.id)).where(Song.status.in_([SongStatus.PROCESSING, SongStatus.UPLOADED]), Song.deleted_at.is_(None))) or 0
    failed_songs = db.scalar(select(func.count(Song.id)).where(Song.status == SongStatus.FAILED, Song.deleted_at.is_(None))) or 0
    return {
        "total_users": total_users,
        "active_users": active_users,
        "total_songs": total_songs,
        "public_songs": public_songs,
        "ready_songs": ready_songs,
        "processing_songs": processing_songs,
        "failed_songs": failed_songs,
    }


@router.get("/all-songs")
def list_all_songs(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    user: User = Depends(current_user),
    db: DbSession = Depends(get_db),
) -> list[dict]:
    _require_admin(user)
    from app.db.models import SeparationJob
    songs = db.scalars(
        select(Song).where(Song.deleted_at.is_(None))
        .order_by(Song.created_at.desc()).offset(offset).limit(limit)
    ).all()
    result = []
    for s in songs:
        job = db.scalars(select(SeparationJob).where(SeparationJob.song_id == s.id).limit(1)).first()
        result.append({
            "id": str(s.id), "title": s.title, "status": s.status,
            "visibility": s.visibility, "model_tier": job.model_tier if job else None,
            "owner_email": s.owner.email if s.owner else None,
            "created_at": s.created_at.isoformat(),
        })
    return result

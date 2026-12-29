import uuid

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database.session import get_db
from ..models import Profile, User
from .security import decode_token

COOKIE = "radar_session"


def require_same_origin(request: Request) -> None:
    """CSRF: other sites cannot add a custom header without a CORS grant, and none is given."""
    if request.method not in ("GET", "HEAD") and request.headers.get("X-Radar") != "1":
        raise HTTPException(403, "Missing request header.")


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    payload = decode_token(request.cookies.get(COOKIE, "")) or {}
    try:
        user = db.get(User, uuid.UUID(payload["sub"]))
    except (KeyError, ValueError):
        user = None
    if not user:
        raise HTTPException(401, "Please sign in.")
    return user


def current_profile(user: User = Depends(current_user), db: Session = Depends(get_db)) -> Profile:
    return db.scalar(select(Profile).where(Profile.user_id == user.id))

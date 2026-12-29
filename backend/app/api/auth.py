import threading
import time

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.dependencies import COOKIE, current_user
from ..core.security import create_access_token, get_password_hash, verify_password
from ..database.session import get_db
from ..models import User

router = APIRouter(prefix="/auth", tags=["auth"])

# ponytail: in memory, per client address. Behind a proxy every client looks the
# same, so read a trusted forwarded address here if this is ever exposed.
_attempts: dict[str, list[float]] = {}
_lock = threading.Lock()
MAX_FAILURES, WINDOW = 5, 300
_DUMMY_HASH = get_password_hash("no such user")


class Login(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=72)


@router.post("/login")
def login(data: Login, request: Request, response: Response, db: Session = Depends(get_db)):
    client, now = request.client.host if request.client else "", time.monotonic()
    with _lock:
        for key in [k for k, times in _attempts.items() if now - times[-1] >= WINDOW]:
            del _attempts[key]
        recent = [t for t in _attempts.get(client, []) if now - t < WINDOW]
        if len(recent) >= MAX_FAILURES:
            raise HTTPException(429, "Too many attempts. Wait five minutes and try again.")
        # Counted before the slow password check, so parallel guesses can't slip through.
        _attempts[client] = recent + [now]
    user = db.scalar(select(User).where(User.email == data.email.strip().lower()))
    ok = verify_password(data.password, user.password_hash if user else _DUMMY_HASH)
    if not (user and ok):
        raise HTTPException(401, "That email and password don't match.")
    with _lock:
        _attempts.pop(client, None)
    response.set_cookie(COOKIE, create_access_token({"sub": str(user.id)}), httponly=True, samesite="strict",
                        secure=settings.COOKIE_SECURE, max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60, path="/")
    return {"email": user.email}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"email": user.email}

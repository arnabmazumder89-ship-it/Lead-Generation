import threading
import time

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.dependencies import COOKIE, current_user
from ..core.security import create_access_token, get_password_hash, verify_password
from ..database.session import get_db
from ..models import User

router = APIRouter(prefix="/auth", tags=["auth"])

# ponytail: in-memory and shared by all callers; fine for one owner on one machine.
_failures: list[float] = []
_lock = threading.Lock()
MAX_FAILURES, WINDOW = 5, 300
_DUMMY_HASH = get_password_hash("no such user")


class Login(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=72)


@router.post("/login")
def login(data: Login, response: Response, db: Session = Depends(get_db)):
    with _lock:
        _failures[:] = [t for t in _failures if time.monotonic() - t < WINDOW]
        if len(_failures) >= MAX_FAILURES:
            raise HTTPException(429, "Too many attempts. Wait five minutes and try again.")
    user = db.scalar(select(User).where(User.email == data.email.strip().lower()))
    ok = verify_password(data.password, user.password_hash if user else _DUMMY_HASH)
    if not (user and ok):
        with _lock:
            _failures.append(time.monotonic())
        raise HTTPException(401, "That email and password don't match.")
    with _lock:
        _failures.clear()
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

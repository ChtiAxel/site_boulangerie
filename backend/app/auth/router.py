from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.auth.deps import COOKIE_NAME, require_admin
from app.auth.models import AdminSession, AdminUser
from app.auth.ratelimit import LoginRateLimiter
from app.auth.security import hash_token, new_session_token, verify_password
from app.config import get_settings
from app.db import get_db
from app.timeutil import now_paris

router = APIRouter(prefix="/api/auth", tags=["auth"])



class LoginIn(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(max_length=255)


class MeOut(BaseModel):
    email: str


def get_limiter(request: Request) -> LoginRateLimiter:
    return request.app.state.login_limiter


@router.post("/login", status_code=204)
def login(
    body: LoginIn,
    request: Request,
    db: Session = Depends(get_db),
    limiter: LoginRateLimiter = Depends(get_limiter),
) -> Response:
    ip = request.client.host if request.client else "unknown"
    if limiter.is_limited(ip, body.email):
        raise HTTPException(429, "Trop de tentatives, réessayez dans 15 minutes")
    if "\x00" in body.email or "\x00" in body.password:  # PostgreSQL rejects NUL
        limiter.record_failure(ip, body.email)
        raise HTTPException(401, "Identifiants incorrects")
    user = db.scalar(select(AdminUser).where(func.lower(AdminUser.email) == body.email.lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        limiter.record_failure(ip, body.email)
        raise HTTPException(401, "Identifiants incorrects")
    limiter.reset(ip, body.email)
    settings = get_settings()
    token = new_session_token()
    db.add(
        AdminSession(
            token_hash=hash_token(token),
            user_id=user.id,
            expires_at=now_paris() + timedelta(days=settings.session_days),
        )
    )
    db.commit()
    response = Response(status_code=204)
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=settings.session_days * 86400,
        httponly=True,
        samesite="strict",
        secure=settings.cookie_secure,
        path="/",
    )
    return response


@router.post("/logout", status_code=204)
def logout(request: Request, db: Session = Depends(get_db)) -> Response:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        db.execute(delete(AdminSession).where(AdminSession.token_hash == hash_token(token)))
        db.commit()
    response = Response(status_code=204)
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, samesite="strict")
    return response


@router.get("/me", response_model=MeOut)
def me(user: AdminUser = Depends(require_admin)) -> MeOut:
    return MeOut(email=user.email)

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import AdminSession, AdminUser
from app.auth.security import hash_token
from app.db import get_db
from app.timeutil import now_paris

COOKIE_NAME = "session"


def require_admin(request: Request, db: Session = Depends(get_db)) -> AdminUser:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        session = db.scalar(
            select(AdminSession).where(AdminSession.token_hash == hash_token(token))
        )
        if session is not None and session.expires_at > now_paris():
            user = db.get(AdminUser, session.user_id)
            if user is not None:
                return user
    raise HTTPException(status_code=401, detail="Authentification requise")

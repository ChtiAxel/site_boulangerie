import hashlib
import secrets

from pwdlib import PasswordHash
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.auth.models import AdminSession, AdminUser

_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return _hasher.verify(password, password_hash)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def ensure_admin(db: Session, email: str, password: str) -> AdminUser:
    """Create the admin if missing; otherwise re-hash and update a differing password."""
    if not password:
        raise ValueError("Le mot de passe administrateur est vide")
    user = db.scalar(select(AdminUser).where(AdminUser.email == email))
    if user is None:
        user = AdminUser(email=email, password_hash=hash_password(password))
        db.add(user)
    elif not verify_password(password, user.password_hash):
        user.password_hash = hash_password(password)
        # Rotating the password revokes every existing session.
        db.execute(delete(AdminSession).where(AdminSession.user_id == user.id))
    db.commit()
    return user

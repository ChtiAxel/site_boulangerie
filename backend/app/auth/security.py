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
    """Keep exactly one admin, with this e-mail (stored lowercase) and password.

    A changed e-mail renames the existing account instead of adding a second one;
    extra accounts are deleted. Any change of identity or password revokes sessions.
    """
    if not password:
        raise ValueError("Le mot de passe administrateur est vide")
    email = email.strip().lower()
    users = list(db.scalars(select(AdminUser).order_by(AdminUser.id)))
    user = next((u for u in users if u.email.lower() == email), None) or (
        users[0] if users else None
    )
    for extra in users:
        if extra is not user:
            db.execute(delete(AdminSession).where(AdminSession.user_id == extra.id))
            db.delete(extra)
    if user is None:
        user = AdminUser(email=email, password_hash=hash_password(password))
        db.add(user)
    else:
        changed = user.email != email
        if changed:
            user.email = email
        if not verify_password(password, user.password_hash):
            user.password_hash = hash_password(password)
            changed = True
        if changed:
            db.execute(delete(AdminSession).where(AdminSession.user_id == user.id))
    db.commit()
    return user

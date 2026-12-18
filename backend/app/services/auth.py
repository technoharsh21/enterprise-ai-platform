
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import ACCESS_TOKEN_EXPIRE_MINUTES
from app.core.security import (
    create_access_token,
    create_refresh_token,
    get_refresh_token_expiry,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.refresh_session import RefreshSession
from app.models.user import User
from app.schemas.auth import UserLogin, UserRegister


def register_user(
    db: Session,
    user_data: UserRegister,
) -> User:
    existing_user = db.scalar(
        select(User).where(User.email == user_data.email)
    )

    if existing_user:
        raise ValueError("Email is already registered")

    new_user = User(
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
    )

    db.add(new_user)

    try:
        db.commit()
        db.refresh(new_user)
    except IntegrityError:
        db.rollback()
        raise ValueError("Email is already registered")

    return new_user


def _create_session(
    db: Session,
    user_id: int,
    family_id: str | None = None,
) -> tuple[RefreshSession, str]:
    raw_token = create_refresh_token()

    session = RefreshSession(
        user_id=user_id,
        family_id=family_id or str(uuid4()),
        token_hash=hash_refresh_token(raw_token),
        expires_at=get_refresh_token_expiry(),
    )

    db.add(session)
    db.flush()

    return session, raw_token


def _build_token_response(
    user_id: int,
    refresh_token: str,
) -> dict:
    return {
        "access_token": create_access_token({
            "sub": str(user_id),
        }),
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }


def login_user(
    db: Session,
    user_data: UserLogin,
) -> dict:
    user = db.scalar(
        select(User).where(User.email == user_data.email)
    )

    if not user or not verify_password(
        user_data.password,
        user.hashed_password,
    ):
        raise ValueError("Invalid email or password")

    if not user.is_active:
        raise ValueError("User account is inactive")

    try:
        _, refresh_token = _create_session(
            db=db,
            user_id=user.id,
        )

        db.commit()

        return _build_token_response(
            user_id=user.id,
            refresh_token=refresh_token,
        )

    except Exception:
        db.rollback()
        raise


def refresh_user_session(
    db: Session,
    raw_token: str,
) -> dict:
    token_hash = hash_refresh_token(raw_token)

    try:
        session = db.scalar(
            select(RefreshSession)
            .where(RefreshSession.token_hash == token_hash)
            .with_for_update()
        )

        if session is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token.",
            )

        now = datetime.now(timezone.utc)

        # A rotated token was reused. Revoke every session
        # in its family because the token may have been stolen.
        if session.revoked_at is not None:
            db.execute(
                update(RefreshSession)
                .where(
                    RefreshSession.family_id == session.family_id,
                    RefreshSession.revoked_at.is_(None),
                )
                .values(revoked_at=now)
            )
            db.commit()

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token reuse detected. Please log in again.",
            )

        expires_at = session.expires_at

        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if expires_at <= now:
            session.revoked_at = now
            db.commit()

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has expired. Please log in again.",
            )

        user = db.get(User, session.user_id)

        if user is None or not user.is_active:
            session.revoked_at = now
            db.commit()

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is inactive or unavailable.",
            )

        session.revoked_at = now

        new_session, new_raw_token = _create_session(
            db=db,
            user_id=user.id,
            family_id=session.family_id,
        )

        session.replaced_by_id = new_session.id

        db.commit()

        return _build_token_response(
            user_id=user.id,
            refresh_token=new_raw_token,
        )

    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise


def logout_user(
    db: Session,
    raw_token: str,
) -> None:
    token_hash = hash_refresh_token(raw_token)

    session = db.scalar(
        select(RefreshSession)
        .where(RefreshSession.token_hash == token_hash)
        .with_for_update()
    )

    if session is None or session.revoked_at is not None:
        return

    session.revoked_at = datetime.now(timezone.utc)

    db.commit()

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.auth import UserRegister
from app.core.security import hash_password

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.auth import UserRegister, UserLogin
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)


def register_user(db: Session, user_data: UserRegister) -> User:
    existing_user = db.scalar(
        select(User).where(User.email == user_data.email)
    )

    if existing_user:
        raise ValueError("Email is already registered")

    hashed_password = hash_password(user_data.password)

    new_user = User(
        email=user_data.email,
        hashed_password=hashed_password
    )

    db.add(new_user)

    try:
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise ValueError("Email is already registered")

    return new_user


def login_user(
    db: Session,
    user_data: UserLogin
) -> dict:

    # Find user by email.
    user = db.scalar(
        select(User).where(
            User.email == user_data.email
        )
    )

    # Reject invalid credentials.
    if not user or not verify_password(
        user_data.password,
        user.hashed_password
    ):
        raise ValueError("Invalid email or password")

    # Prevent inactive users from logging in.
    if not user.is_active:
        raise ValueError("User account is inactive")

    # Generate JWT access token.
    access_token = create_access_token(
        {"sub": str(user.id)}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }
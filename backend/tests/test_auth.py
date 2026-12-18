import pytest

def test_register_user(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "newuser@example.com",
            "password": "NewUser@123"
        }
    )

    assert response.status_code == 201
    assert response.json()["email"] == "newuser@example.com"
    assert "hashed_password" not in response.json()


def test_register_duplicate_user(client, test_user):
    response = client.post(
        "/api/auth/register",
        json={
            "email": test_user.email,
            "password": "Another@123"
        }
    )

    assert response.status_code == 409


def test_login_success(client, test_user):
    response = client.post(
        "/api/auth/login",
        json={
            "email": test_user.email,
            "password": "Test@12345"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_invalid_password(client, test_user):
    response = client.post(
        "/api/auth/login",
        json={
            "email": test_user.email,
            "password": "WrongPassword@123"
        }
    )

    assert response.status_code == 401


def test_get_current_user_success(auth_client, test_user):
    response = auth_client.get("/api/auth/me")

    assert response.status_code == 200
    assert response.json()["id"] == test_user.id
    assert response.json()["email"] == test_user.email


def test_get_current_user_without_token(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_knowledge_api_without_token(client):
    response = client.get("/api/knowledge/")

    assert response.status_code == 401



def test_register_duplicate_email_database_constraint(
    db_session,
    test_user
):
    from sqlalchemy.exc import IntegrityError

    from app.models.user import User

    duplicate_user = User(
        email=test_user.email,
        hashed_password="some_hashed_password",
        is_active=True
    )

    db_session.add(duplicate_user)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()

    # Verify that the session works after rollback.
    existing_user = db_session.query(User).filter_by(
        email=test_user.email
    ).first()

    assert existing_user is not None


from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import SECRET_KEY, ALGORITHM


def test_get_current_user_with_expired_token(client):
    expired_payload = {
        "sub": "1",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=5)
    }

    expired_token = jwt.encode(
        expired_payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {expired_token}"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"


def test_get_current_user_with_invalid_token(client):
    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": "Bearer invalid.jwt.token"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"


def test_get_current_user_with_inactive_account(
    client,
    db_session
):
    from app.models.user import User
    from app.core.security import create_access_token

    inactive_user = User(
        email="inactive@example.com",
        hashed_password="some_hashed_password",
        is_active=False
    )

    db_session.add(inactive_user)
    db_session.commit()
    db_session.refresh(inactive_user)

    token = create_access_token({
        "sub": str(inactive_user.id)
    })

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"

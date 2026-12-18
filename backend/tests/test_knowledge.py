
def test_create_knowledge(auth_client):
    response = auth_client.post(
        "/api/knowledge/",
        json={
            "title": "Introduction to AI",
            "content": "Artificial intelligence enables machines to perform intelligent tasks."
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Introduction to AI"
    assert data["content"] == (
        "Artificial intelligence enables machines to perform intelligent tasks."
    )
    assert "id" in data


def test_knowledge_crud(auth_client):
    # 1. Create
    create_response = auth_client.post(
        "/api/knowledge/",
        json={
            "title": "Machine Learning",
            "content": "Machine learning is a subset of artificial intelligence."
        }
    )

    assert create_response.status_code == 201

    knowledge_id = create_response.json()["id"]

    # 2. Retrieve by ID
    get_response = auth_client.get(
        f"/api/knowledge/{knowledge_id}"
    )

    assert get_response.status_code == 200
    assert get_response.json()["title"] == "Machine Learning"

    # 3. Update
    update_response = auth_client.put(
        f"/api/knowledge/{knowledge_id}",
        json={
            "title": "Deep Learning",
            "content": "Deep learning uses neural networks with multiple layers."
        }
    )

    assert update_response.status_code == 200
    assert update_response.json()["title"] == "Deep Learning"

    # 4. Delete
    delete_response = auth_client.delete(
        f"/api/knowledge/{knowledge_id}"
    )

    assert delete_response.status_code == 204

    # 5. Verify deletion
    get_deleted_response = auth_client.get(
        f"/api/knowledge/{knowledge_id}"
    )

    assert get_deleted_response.status_code == 404


def test_knowledge_validation(auth_client):
    # Invalid: title is too short
    response = auth_client.post(
        "/api/knowledge/",
        json={
            "title": "AI",
            "content": "This is valid content for testing."
        }
    )

    assert response.status_code == 422

    # Invalid: content is too short
    response = auth_client.post(
        "/api/knowledge/",
        json={
            "title": "Artificial Intelligence",
            "content": "Short"
        }
    )

    assert response.status_code == 422

    # Invalid: title is missing
    response = auth_client.post(
        "/api/knowledge/",
        json={
            "content": "This is valid content for testing."
        }
    )

    assert response.status_code == 422

    # Valid input
    response = auth_client.post(
        "/api/knowledge/",
        json={
            "title": "Artificial Intelligence",
            "content": "This is valid content for testing."
        }
    )

    assert response.status_code == 201

def test_knowledge_pagination(auth_client):
    # Create 5 knowledge records
    for i in range(1, 6):
        response = auth_client.post(
            "/api/knowledge/",
            json={
                "title": f"Knowledge Record {i}",
                "content": f"This is test knowledge content number {i}."
            }
        )
        assert response.status_code == 201

    # First page
    response = auth_client.get(
        "/api/knowledge/?skip=0&limit=2"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 5
    assert data["skip"] == 0
    assert data["limit"] == 2
    assert len(data["items"]) == 2

    # Second page
    response = auth_client.get(
        "/api/knowledge/?skip=2&limit=2"
    )

    data = response.json()

    assert len(data["items"]) == 2
    assert data["items"][0]["id"] != data["items"][1]["id"]

    # Third page
    response = auth_client.get(
        "/api/knowledge/?skip=4&limit=2"
    )

    data = response.json()

    assert len(data["items"]) == 1


def test_pagination_metadata(auth_client):
    # Create 5 records
    for i in range(1, 6):
        response = auth_client.post(
            "/api/knowledge/",
            json={
                "title": f"Metadata Test {i}",
                "content": f"This is pagination metadata test record {i}."
            }
        )
        assert response.status_code == 201

    # First page
    response = auth_client.get(
        "/api/knowledge/?skip=0&limit=2"
    )

    data = response.json()

    assert data["total"] == 5
    assert data["total_pages"] == 3
    assert data["current_page"] == 1
    assert data["has_next"] is True
    assert data["has_previous"] is False

    # Last page
    response = auth_client.get(
        "/api/knowledge/?skip=4&limit=2"
    )

    data = response.json()

    assert data["current_page"] == 3
    assert data["has_next"] is False
    assert data["has_previous"] is True
    assert len(data["items"]) == 1


def test_empty_knowledge_pagination(auth_client):
    response = auth_client.get(
        "/api/knowledge/?skip=0&limit=10"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 0
    assert data["total_pages"] == 0
    assert data["current_page"] == 1
    assert data["has_next"] is False
    assert data["has_previous"] is False
    assert data["items"] == []


def test_invalid_pagination_parameters(auth_client):
    # Negative skip
    response = auth_client.get(
        "/api/knowledge/?skip=-1&limit=10"
    )
    assert response.status_code == 422

    # Zero limit
    response = auth_client.get(
        "/api/knowledge/?skip=0&limit=0"
    )
    assert response.status_code == 422

    # Limit exceeds maximum of 100
    response = auth_client.get(
        "/api/knowledge/?skip=0&limit=101"
    )
    assert response.status_code == 422


from app.models.user import User
from app.core.security import hash_password, create_access_token


def create_second_user(db_session):
    user = User(
        email="user2@example.com",
        hashed_password=hash_password("User2@12345"),
        is_active=True
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


def get_user_headers(user):
    token = create_access_token({
        "sub": str(user.id)
    })

    return {
        "Authorization": f"Bearer {token}"
    }


def test_user_can_only_see_own_knowledge(
    auth_client,
    db_session,
    test_user
):
    # Create knowledge for User 1.
    response = auth_client.post(
        "/api/knowledge/",
        json={
            "title": "User 1 Knowledge",
            "content": "This knowledge belongs to user one."
        }
    )

    assert response.status_code == 201

    # Create User 2.
    second_user = create_second_user(db_session)

    # Authenticate as User 2.
    headers = get_user_headers(second_user)

    response = auth_client.get(
        "/api/knowledge/",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_user_cannot_access_others_knowledge(
    auth_client,
    db_session
):
    # User 1 creates a knowledge item.
    response = auth_client.post(
        "/api/knowledge/",
        json={
            "title": "Private Knowledge",
            "content": "This belongs only to the first user."
        }
    )

    assert response.status_code == 201
    knowledge_id = response.json()["id"]

    # Create and authenticate User 2.
    second_user = create_second_user(db_session)
    headers = get_user_headers(second_user)

    # User 2 tries to access User 1's knowledge.
    response = auth_client.get(
        f"/api/knowledge/{knowledge_id}",
        headers=headers
    )

    assert response.status_code == 404


def test_user_cannot_update_others_knowledge(
    auth_client,
    db_session
):
    response = auth_client.post(
        "/api/knowledge/",
        json={
            "title": "Original Knowledge",
            "content": "Original content belongs to user one."
        }
    )

    knowledge_id = response.json()["id"]

    second_user = create_second_user(db_session)
    headers = get_user_headers(second_user)

    response = auth_client.put(
        f"/api/knowledge/{knowledge_id}",
        json={
            "title": "Hacked Knowledge",
            "content": "Trying to modify another user's record."
        },
        headers=headers
    )

    assert response.status_code == 404


def test_user_cannot_delete_others_knowledge(
    auth_client,
    db_session
):
    response = auth_client.post(
        "/api/knowledge/",
        json={
            "title": "Protected Knowledge",
            "content": "This record should not be deleted by user two."
        }
    )

    knowledge_id = response.json()["id"]

    second_user = create_second_user(db_session)
    headers = get_user_headers(second_user)

    response = auth_client.delete(
        f"/api/knowledge/{knowledge_id}",
        headers=headers
    )

    assert response.status_code == 404

    # Confirm User 1's record still exists.
    response = auth_client.get(
        f"/api/knowledge/{knowledge_id}"
    )

    assert response.status_code == 200

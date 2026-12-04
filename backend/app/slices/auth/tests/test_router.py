"""API tests for auth router."""

from app.core.config import settings

AUTH_PREFIX = f"{settings.api_prefix}/auth"


def test_register_returns_user(client):
    response = client.post(
        f"{AUTH_PREFIX}/register",
        json={"email": "viewer@example.com", "password": "Password123", "full_name": "Viewer User"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["user"]["email"] == "viewer@example.com"
    assert body["user"]["role"] == "viewer"


def test_register_allows_analyst_role(client):
    response = client.post(
        f"{AUTH_PREFIX}/register",
        json={
            "email": "analyst@example.com",
            "password": "Password123",
            "full_name": "Analyst User",
            "role": "analyst",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["user"]["email"] == "analyst@example.com"
    assert body["user"]["role"] == "analyst"


def test_register_rejects_admin_role(client):
    response = client.post(
        f"{AUTH_PREFIX}/register",
        json={
            "email": "admin-attempt@example.com",
            "password": "Password123",
            "full_name": "Admin Attempt",
            "role": "admin",
        },
    )
    assert response.status_code == 422


def test_login_sets_refresh_and_csrf_cookies(client):
    response = client.post(
        f"{AUTH_PREFIX}/login",
        json={"email": "admin@example.com", "password": "Password123"},
    )
    assert response.status_code == 200
    assert settings.auth_refresh_cookie_name in response.cookies
    assert settings.auth_csrf_cookie_name in response.cookies
    assert response.json()["access_token"] == "access-token"


def test_refresh_requires_refresh_cookie(client):
    response = client.post(f"{AUTH_PREFIX}/refresh")
    assert response.status_code == 401
    body = response.json()
    assert body["error_code"] == "REFRESH_TOKEN_MISSING"


def test_me_returns_current_user(client):
    response = client.get(f"{AUTH_PREFIX}/me", headers={"Authorization": "Bearer anything"})
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "admin"


def test_admin_list_users(client):
    response = client.get(f"{AUTH_PREFIX}/users", headers={"Authorization": "Bearer anything"})
    assert response.status_code == 200
    assert len(response.json()["users"]) == 1


def test_admin_patch_user(client, fake_auth_service):
    response = client.patch(
        f"{AUTH_PREFIX}/users/{fake_auth_service.user.id}",
        json={"role": "analyst", "is_active": True},
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["role"] == "analyst"


def test_admin_delete_user(client, fake_auth_service):
    response = client.delete(
        f"{AUTH_PREFIX}/users/{fake_auth_service.user.id}",
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 200
    assert response.json()["message"] == "User deleted successfully"


def test_admin_bulk_delete_users(client, fake_auth_service):
    response = client.post(
        f"{AUTH_PREFIX}/users/bulk-delete",
        json={"user_ids": [str(fake_auth_service.user.id)]},
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["requested"] == 1
    assert body["processed"] == 0
    assert body["skipped"] == 1

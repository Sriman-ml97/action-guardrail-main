import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET", "test-secret-for-testing")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("DATABASE_URL", "")
os.environ.setdefault("POLICIES_PATH", "policies/policies.yaml")

from app.main import create_app
from app.auth.dependencies import get_current_user
from app.database.session import get_db
from app.auth.jwt_handler import create_access_token


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


class TestLogin:
    def test_login_no_credentials(self, client):
        resp = client.post("/auth/login", json={})
        assert resp.status_code == 422

    def test_login_wrong_method(self, client):
        resp = client.get("/auth/login")
        assert resp.status_code == 405

    def test_login_returns_token_response_keys(self, client):
        with patch("app.services.auth_service.AuthService.login") as mock_login:
            mock_login.return_value = "test.jwt.token"
            resp = client.post("/auth/login", json={
                "username": "testuser",
                "password": "testpass",
            })
            assert resp.status_code == 200
            data = resp.json()
            assert "access_token" in data


class TestAuthEndpoints:
    def test_register_creates_user(self, client):
        with patch("app.services.auth_service.AuthService.register") as mock_reg:
            mock_user = MagicMock()
            mock_user.id = 1
            mock_user.username = "newuser"
            mock_user.email = "new@example.com"
            mock_user.role = "user"
            mock_user.is_active = True
            created_at = MagicMock()
            created_at.isoformat.return_value = "2025-01-01T00:00:00"
            mock_user.created_at = created_at
            mock_reg.return_value = mock_user

            resp = client.post("/auth/register", json={
                "username": "newuser",
                "email": "new@example.com",
                "password": "testpass123",
            })
            assert resp.status_code == 201
            data = resp.json()
            assert data["username"] == "newuser"

    def test_register_duplicate_username(self, client):
        from fastapi import HTTPException, status
        with patch("app.services.auth_service.AuthService.register") as mock_reg:
            mock_reg.side_effect = HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username already exists",
            )
            resp = client.post("/auth/register", json={
                "username": "existing",
                "email": "existing@example.com",
                "password": "testpass123",
            })
            assert resp.status_code == 409

    def test_register_duplicate_email(self, client):
        from fastapi import HTTPException, status
        with patch("app.services.auth_service.AuthService.register") as mock_reg:
            mock_reg.side_effect = HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already exists",
            )
            resp = client.post("/auth/register", json={
                "username": "user2",
                "email": "existing@example.com",
                "password": "testpass123",
            })
            assert resp.status_code == 409

    def test_register_invalid_email(self, client):
        resp = client.post("/auth/register", json={
            "username": "testuser",
            "email": "not-an-email",
            "password": "testpass123",
        })
        assert resp.status_code == 422

    def test_me_requires_auth(self, client):
        resp = client.get("/auth/me")
        assert resp.status_code == 401

    def test_me_with_valid_token(self, client):
        from app.auth.dependencies import get_current_user
        user = MagicMock()
        user.id = 1
        user.username = "testuser"
        user.email = "test@example.com"
        user.role = "admin"
        user.is_active = True
        created_at = MagicMock()
        created_at.isoformat.return_value = "2025-01-01T00:00:00"
        user.created_at = created_at

        app = create_app()
        app.dependency_overrides[get_current_user] = lambda: user
        app.dependency_overrides[get_db] = lambda: AsyncMock()

        token = create_access_token({"sub": "1", "role": "admin"})
        with TestClient(app) as c:
            resp = c.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
            assert resp.status_code == 200
            data = resp.json()
            assert data["username"] == "testuser"
            assert data["email"] == "test@example.com"

        app.dependency_overrides.clear()


class TestJWTProtectedEndpoints:
    def test_endpoint_without_token(self, client):
        resp = client.get("/policies")
        assert resp.status_code == 401

    def test_endpoint_with_invalid_token(self, client):
        resp = client.get("/policies", headers={"Authorization": "Bearer invalid.token.here"})
        assert resp.status_code == 401

    def test_endpoint_with_expired_token(self, client, app):
        from datetime import datetime, timedelta, timezone
        from jose import jwt
        from app.core.config import settings

        expired_token = jwt.encode(
            {
                "sub": "1",
                "exp": datetime.now(timezone.utc) - timedelta(hours=1),
                "iat": datetime.now(timezone.utc) - timedelta(hours=2),
                "iss": settings.app_name,
            },
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        resp = client.get("/policies", headers={"Authorization": f"Bearer {expired_token}"})
        assert resp.status_code == 401


class TestRBAC:
    def _make_app_with_user(self, role: str):
        from app.main import create_app
        from app.database.session import get_db
        app = create_app()

        user = MagicMock()
        user.id = 1
        user.username = f"{role}user"
        user.email = f"{role}@example.com"
        user.role = role
        user.is_active = True
        user.locked_until = None

        app.dependency_overrides[get_current_user] = lambda: user
        app.dependency_overrides[get_db] = lambda: AsyncMock()
        return app

    def test_user_cannot_access_admin_endpoints(self):
        app = self._make_app_with_user("user")
        token = create_access_token({"sub": "2", "role": "user"})
        with TestClient(app) as c:
            resp = c.get("/admin/config", headers={"Authorization": f"Bearer {token}"})
            assert resp.status_code == 403

    def test_admin_can_access_admin_endpoints(self):
        app = self._make_app_with_user("admin")
        token = create_access_token({"sub": "1", "role": "admin"})
        with patch("app.repositories.config_repository.ConfigRepository.get_all") as mock_get:
            mock_get.return_value = []
            with TestClient(app) as c:
                resp = c.get("/admin/config", headers={"Authorization": f"Bearer {token}"})
                assert resp.status_code == 200

    def test_user_cannot_access_hitl(self):
        app = self._make_app_with_user("user")
        token = create_access_token({"sub": "2", "role": "user"})
        with TestClient(app) as c:
            resp = c.get("/hitl", headers={"Authorization": f"Bearer {token}"})
            assert resp.status_code == 403

    def test_reviewer_can_access_hitl(self):
        app = self._make_app_with_user("reviewer")
        token = create_access_token({"sub": "3", "role": "reviewer"})
        with patch("app.repositories.hitl_repository.HITLRepository.list_pending") as mock_list:
            mock_list.return_value = []
            with TestClient(app) as c:
                resp = c.get("/hitl", headers={"Authorization": f"Bearer {token}"})
                assert resp.status_code == 200

    def test_user_cannot_access_audit(self):
        app = self._make_app_with_user("user")
        token = create_access_token({"sub": "2", "role": "user"})
        with TestClient(app) as c:
            resp = c.get("/audit", headers={"Authorization": f"Bearer {token}"})
            assert resp.status_code == 403

    def test_auditor_can_access_audit(self):
        app = self._make_app_with_user("auditor")
        token = create_access_token({"sub": "4", "role": "auditor"})
        with patch("app.repositories.audit_repository.AuditRepository.list") as mock_list:
            mock_list.return_value = ([], 0)
            with TestClient(app) as c:
                resp = c.get("/audit", headers={"Authorization": f"Bearer {token}"})
                assert resp.status_code == 200

    def test_admin_role_hierarchy(self):
        from app.auth.dependencies import _user_has_role
        assert _user_has_role("admin", "admin") is True
        assert _user_has_role("admin", "reviewer") is True
        assert _user_has_role("admin", "auditor") is True
        assert _user_has_role("admin", "user") is True

    def test_user_role_hierarchy(self):
        from app.auth.dependencies import _user_has_role
        assert _user_has_role("user", "user") is True
        assert _user_has_role("user", "admin") is False
        assert _user_has_role("user", "reviewer") is False

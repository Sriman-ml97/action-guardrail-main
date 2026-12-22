import pytest
from unittest.mock import patch, AsyncMock, MagicMock


REGISTER_PAYLOAD = {
    "username": "newuser",
    "email": "newuser@example.com",
    "password": "StrongP@ss1",
    "role": "user",
}

LOGIN_PAYLOAD = {"username": "newuser", "password": "StrongP@ss1"}


class TestRegister:
    def test_register_success(self, client, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        mock_user = MagicMock()
        mock_user.id = 1
        mock_user.username = "newuser"
        mock_user.email = "newuser@example.com"
        mock_user.role = "user"
        mock_user.is_active = True
        created_at = MagicMock()
        created_at.isoformat.return_value = "2025-01-01T00:00:00"
        mock_user.created_at = created_at
        mock_db_session.add.return_value = None
        mock_db_session.commit.return_value = None
        mock_db_session.refresh.side_effect = lambda x: None

        with patch("app.repositories.user_repository.UserRepository.create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_user
            resp = client.post("/auth/register", json=REGISTER_PAYLOAD)

        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "newuser"
        assert data["email"] == "newuser@example.com"
        assert data["role"] == "user"
        assert data["is_active"] is True
        assert "id" in data
        assert "created_at" in data

    def test_register_duplicate_username(self, client, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = MagicMock()

        resp = client.post("/auth/register", json=REGISTER_PAYLOAD)
        assert resp.status_code == 409
        assert "Username already exists" in resp.json()["detail"]

    def test_register_duplicate_email(self, client, override_get_db, mock_db_session):
        mock_db_session.execute.side_effect = [
            AsyncMock(scalar_one_or_none=lambda: None),
            AsyncMock(scalar_one_or_none=lambda: MagicMock()),
        ]

        resp = client.post("/auth/register", json=REGISTER_PAYLOAD)
        assert resp.status_code == 409
        assert "Email already exists" in resp.json()["detail"]

    def test_register_invalid_email(self, client, override_get_db, mock_db_session):
        payload = {**REGISTER_PAYLOAD, "email": "not-an-email"}
        resp = client.post("/auth/register", json=payload)
        assert resp.status_code == 422

    def test_register_missing_fields(self, client, override_get_db, mock_db_session):
        resp = client.post("/auth/register", json={})
        assert resp.status_code == 422

    def test_register_empty_password(self, client, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None
        payload = {**REGISTER_PAYLOAD, "password": ""}
        resp = client.post("/auth/register", json=payload)
        assert resp.status_code == 422


class TestLogin:
    def test_login_success(self, client, override_get_db, mock_db_session):
        mock_user = MagicMock()
        mock_user.username = "newuser"
        mock_user.role = "user"
        mock_user.is_active = True
        mock_user.password_hash = "$2b$12$" + "x" * 53
        mock_user.failed_login_attempts = 0
        mock_user.locked_until = None

        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_user

        with patch("app.services.auth_service.verify_password", return_value=True):
            resp = client.post("/auth/login", json=LOGIN_PAYLOAD)

        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert len(data["access_token"]) > 20

    def test_login_invalid_username(self, client, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.post("/auth/login", json=LOGIN_PAYLOAD)
        assert resp.status_code == 401
        assert "Invalid username or password" in resp.json()["detail"]

    def test_login_wrong_password(self, client, override_get_db, mock_db_session):
        mock_user = MagicMock()
        mock_user.password_hash = "$2b$12$" + "x" * 53
        mock_user.is_active = True
        mock_user.failed_login_attempts = 0
        mock_user.locked_until = None
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_user

        with patch("app.services.auth_service.verify_password", return_value=False):
            resp = client.post("/auth/login", json=LOGIN_PAYLOAD)

        assert resp.status_code == 401

    def test_login_inactive_user(self, client, override_get_db, mock_db_session):
        mock_user = MagicMock()
        mock_user.password_hash = "$2b$12$" + "x" * 53
        mock_user.is_active = False
        mock_user.failed_login_attempts = 0
        mock_user.locked_until = None
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_user

        with patch("app.services.auth_service.verify_password", return_value=True):
            resp = client.post("/auth/login", json=LOGIN_PAYLOAD)

        assert resp.status_code == 401
        assert "inactive" in resp.json()["detail"].lower()

    def test_login_missing_credentials(self, client, override_get_db, mock_db_session):
        resp = client.post("/auth/login", json={})
        assert resp.status_code == 422


class TestMe:
    def test_me_success(self, client, admin_headers, override_get_db, mock_db_session):
        mock_user = MagicMock()
        mock_user.id = 1
        mock_user.username = "admin"
        mock_user.email = "admin@example.com"
        mock_user.role = "admin"
        mock_user.is_active = True
        mock_user.failed_login_attempts = 0
        mock_user.locked_until = None
        created_at = MagicMock()
        created_at.isoformat.return_value = "2025-01-01T00:00:00"
        mock_user.created_at = created_at

        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_user

        resp = client.get("/auth/me", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == "admin"
        assert data["role"] == "admin"
        assert data["is_active"] is True

    def test_me_no_token(self, client, override_get_db, mock_db_session):
        resp = client.get("/auth/me")
        assert resp.status_code == 401

    def test_me_invalid_token(self, client):
        resp = client.get("/auth/me", headers={"Authorization": "Bearer invalidtoken"})
        assert resp.status_code == 401

    def test_me_expired_token(self, client):
        from app.auth.jwt_handler import create_access_token
        from datetime import datetime, timedelta, timezone
        import time
        with patch("app.auth.jwt_handler.settings.access_token_expire_minutes", -1):
            token = create_access_token({"sub": "1"})
            time.sleep(0.1)
            resp = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
            assert resp.status_code == 401

    def test_me_user_not_found(self, client, override_get_db, mock_db_session, admin_headers):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None
        resp = client.get("/auth/me", headers=admin_headers)
        assert resp.status_code == 401

    def test_me_inactive_user(self, client, override_get_db, mock_db_session, admin_headers):
        mock_user = MagicMock()
        mock_user.is_active = False
        mock_user.failed_login_attempts = 0
        mock_user.locked_until = None
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_user

        resp = client.get("/auth/me", headers=admin_headers)
        assert resp.status_code == 401

    def test_me_response_shape(self, client, override_get_db, mock_db_session, admin_headers):
        mock_user = MagicMock()
        mock_user.id = 1
        mock_user.username = "admin"
        mock_user.email = "admin@example.com"
        mock_user.role = "admin"
        mock_user.is_active = True
        mock_user.failed_login_attempts = 0
        mock_user.locked_until = None
        created_at = MagicMock()
        created_at.isoformat.return_value = "2025-01-01T00:00:00"
        mock_user.created_at = created_at
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_user

        resp = client.get("/auth/me", headers=admin_headers)
        data = resp.json()
        assert set(data.keys()) == {"id", "username", "email", "role", "is_active", "created_at"}

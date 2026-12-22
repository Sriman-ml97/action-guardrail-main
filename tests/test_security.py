import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET", "test-secret-for-testing")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("DATABASE_URL", "")
os.environ.setdefault("POLICIES_PATH", "policies/policies.yaml")

from app.auth.jwt_handler import create_access_token, decode_access_token
from app.auth.hashing import hash_password, verify_password
from app.core.middleware import RateLimitMiddleware, SecurityHeadersMiddleware
from app.core.config import settings


class TestJWTToken:
    def test_create_and_decode(self):
        token = create_access_token({"sub": "1", "role": "admin"})
        assert token is not None
        payload = decode_access_token(token)
        assert payload is not None
        assert payload["sub"] == "1"
        assert payload["role"] == "admin"

    def test_decode_invalid_token(self):
        payload = decode_access_token("invalid.token.here")
        assert payload is None

    def test_decode_expired_token(self):
        from datetime import datetime, timedelta, timezone
        from jose import jwt
        expired = jwt.encode(
            {
                "sub": "1",
                "exp": datetime.now(timezone.utc) - timedelta(hours=1),
                "iat": datetime.now(timezone.utc) - timedelta(hours=2),
                "iss": settings.app_name,
            },
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        payload = decode_access_token(expired)
        assert payload is None

    def test_token_without_required_claims(self):
        from jose import jwt
        bad = jwt.encode(
            {"sub": "1"},
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        payload = decode_access_token(bad)
        assert payload is None

    def test_token_with_wrong_issuer(self):
        from datetime import datetime, timedelta, timezone
        from jose import jwt
        bad = jwt.encode(
            {
                "sub": "1",
                "exp": datetime.now(timezone.utc) + timedelta(hours=1),
                "iat": datetime.now(timezone.utc),
                "iss": "wrong-app",
            },
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        payload = decode_access_token(bad)
        assert payload is None

    def test_token_contains_role(self):
        token = create_access_token({"sub": "2", "role": "user"})
        payload = decode_access_token(token)
        assert payload["role"] == "user"

    def test_token_contains_standard_claims(self):
        token = create_access_token({"sub": "1", "role": "admin"})
        payload = decode_access_token(token)
        assert "exp" in payload
        assert "iat" in payload
        assert "iss" in payload


class TestPasswordHashing:
    def test_hash_password(self):
        h = hash_password("testpassword123")
        assert h is not None
        assert h != "testpassword123"

    def test_verify_correct_password(self):
        h = hash_password("testpassword123")
        assert verify_password("testpassword123", h) is True

    def test_verify_wrong_password(self):
        h = hash_password("testpassword123")
        assert verify_password("wrongpassword", h) is False

    def test_hash_is_deterministic_check(self):
        h1 = hash_password("samepassword")
        h2 = hash_password("samepassword")
        assert h1 != h2
        assert verify_password("samepassword", h1) is True
        assert verify_password("samepassword", h2) is True


class TestSecurityHeaders:
    def test_security_headers_middleware(self):
        from app.main import create_app
        app = create_app()
        with TestClient(app) as client:
            resp = client.get("/ping")
            assert resp.headers.get("X-Content-Type-Options") == "nosniff"
            assert resp.headers.get("X-Frame-Options") == "DENY"
            assert resp.headers.get("Strict-Transport-Security") is not None
            assert resp.headers.get("Referrer-Policy") is not None
            assert resp.headers.get("Permissions-Policy") is not None


class TestEnvironmentConfig:
    def test_default_jwt_secret_warning_development(self):
        assert settings.jwt_secret is not None
        assert settings.app_env == "development"

    def test_cors_origins_list(self):
        origins = settings.cors_origins_list
        assert isinstance(origins, list)
        assert len(origins) > 0


class TestSecurityEventCreation:
    @pytest.mark.asyncio
    async def test_create_security_event(self):
        from app.repositories.security_repository import SecurityRepository
        mock_db = AsyncMock()
        execute_result = AsyncMock()
        execute_result.scalar.return_value = 1
        mock_db.execute.return_value = execute_result

        async def mock_refresh(obj):
            obj.id = 1
        mock_db.refresh = mock_refresh

        await SecurityRepository.create(
            mock_db,
            event_type="test_event",
            severity="info",
            username="testuser",
        )
        assert mock_db.add.called
        assert mock_db.commit.called

import pytest
from jose import jwt
from passlib.hash import bcrypt

from app.core.config import settings
from app.auth.jwt_handler import create_access_token
from app.auth.hashing import hash_password, verify_password


class TestPasswordHashing:
    def test_hash_password(self):
        pw = "StrongPassword123"
        hashed = hash_password(pw)
        assert hashed != pw
        assert bcrypt.verify(pw, hashed)

    def test_verify_correct_password(self):
        pw = "StrongPassword123"
        hashed = hash_password(pw)
        assert verify_password(pw, hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("StrongPassword123")
        assert verify_password("WrongPassword", hashed) is False


class TestJWTToken:
    def test_create_access_token_contains_sub(self):
        token = create_access_token(data={"sub": "testuser"})
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        assert payload["sub"] == "testuser"

    def test_create_access_token_has_expiry(self):
        token = create_access_token(data={"sub": "testuser"})
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        assert "exp" in payload

    def test_create_token_with_extra_claims(self):
        token = create_access_token(data={"sub": "admin", "role": "admin"})
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        assert payload["role"] == "admin"

    def test_token_is_string(self):
        token = create_access_token(data={"sub": "test"})
        assert isinstance(token, str)
        assert len(token) > 20

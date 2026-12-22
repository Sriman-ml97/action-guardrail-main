import logging
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.hashing import hash_password, verify_password
from app.auth.jwt_handler import create_access_token
from app.repositories.user_repository import UserRepository
from app.repositories.security_repository import SecurityRepository

logger = logging.getLogger("action-guardrails")

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


class AuthService:

    @staticmethod
    async def register(
        db: AsyncSession,
        username: str,
        email: str,
        password: str,
        role: str = "user",
    ):
        if await UserRepository.get_by_username(db, username):
            logger.warning("Registration failed — username already exists: %s", username)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username already exists",
            )
        if await UserRepository.get_by_email(db, email):
            logger.warning("Registration failed — email already exists: %s", email)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already exists",
            )

        password_hash = hash_password(password)
        user = await UserRepository.create(db, username, email, password_hash, role)
        logger.info("User registered: %s (role=%s)", user.username, user.role)
        return user

    @staticmethod
    async def login(db: AsyncSession, username: str, password: str) -> str:
        user = await UserRepository.get_by_username(db, username)
        if not user or not verify_password(password, user.password_hash):
            logger.warning("Failed login attempt for username: %s", username)
            if user:
                user.failed_login_attempts += 1
                if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
                    user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=LOCKOUT_MINUTES)
                    logger.warning("Account locked due to failed attempts: %s", username)
                await db.commit()
                await SecurityRepository.create(
                    db,
                    event_type="failed_login",
                    severity="warning",
                    username=username,
                    details={"reason": "invalid_credentials", "attempts": user.failed_login_attempts},
                )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
            )

        if user.locked_until and user.locked_until > datetime.now(timezone.utc):
            logger.warning("Login blocked — account locked: %s", username)
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=f"Account locked until {user.locked_until.isoformat()}",
            )

        if not user.is_active:
            logger.warning("Login blocked — inactive user: %s", username)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is inactive",
            )

        user.failed_login_attempts = 0
        user.locked_until = None
        await db.commit()

        token = create_access_token({"sub": str(user.id), "role": user.role})
        logger.info("User logged in: %s (role=%s)", user.username, user.role)
        return token

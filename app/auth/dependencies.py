import logging
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Request, status
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt_handler import decode_access_token
from app.auth.security import oauth2_scheme
from app.core.logging import set_request_context
from app.database.session import get_db
from app.repositories.user_repository import UserRepository

logger = logging.getLogger("action-guardrails")

ROLE_HIERARCHY = {
    "admin": {"admin", "reviewer", "auditor", "user"},
    "reviewer": {"reviewer", "user"},
    "auditor": {"auditor"},
    "user": {"user"},
}


def _user_has_role(user_role: str, required_role: str) -> bool:
    return required_role in ROLE_HIERARCHY.get(user_role, {user_role})


async def get_current_user(
    request: Request,
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
):
    payload = decode_access_token(token)
    if payload is None:
        logger.warning("Authentication failed — invalid token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    user_id_str = payload.get("sub")
    if user_id_str is None:
        logger.warning("Authentication failed — token missing subject")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    try:
        user_id = int(user_id_str)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    user = await UserRepository.get_by_id(db, user_id)

    if user is None:
        logger.warning("Authentication failed — user not found for token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    if user.locked_until and user.locked_until > datetime.now(timezone.utc):
        logger.warning("Authentication failed — account locked: %s", user.username)
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail="Account is locked",
        )

    if not user.is_active:
        logger.warning("Authentication failed — inactive user: %s", user.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive",
        )

    request.state.user = user
    set_request_context(
        getattr(request.state, "request_id", None),
        user.username,
    )

    return user


def _require_role(*roles: str):
    async def role_checker(current_user=Depends(get_current_user)):
        if not any(_user_has_role(current_user.role, r) for r in roles):
            logger.warning(
                "Permission denied — user %s (role=%s) tried to access endpoint requiring %s",
                current_user.username,
                current_user.role,
                roles,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user
    return role_checker


require_admin = _require_role("admin")
require_reviewer = _require_role("reviewer")
require_auditor = _require_role("auditor")
require_user = _require_role("user")
require_audit = _require_role("reviewer", "auditor")

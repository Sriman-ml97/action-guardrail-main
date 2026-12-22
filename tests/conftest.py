import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from evaluator.evaluator import PolicyEvaluator
from models.action import Action
from models.evaluation_result import EvaluationResult
from policies.policy_loader import PolicyLoader

os.environ.setdefault("JWT_SECRET", "test-secret-for-testing")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("DATABASE_URL", "")
os.environ.setdefault("POLICIES_PATH", "policies/policies.yaml")

from app.core.config import settings
from app.main import create_app
from app.auth.dependencies import get_current_user
from app.database.session import get_db
from app.services.guardrail_service import GuardrailService

policies = PolicyLoader.load(settings.policies_path)


# ── Existing fixtures (preserved for backward compat) ──

@pytest.fixture
def policy_list():
    return policies


@pytest.fixture
def block_action():
    return Action(tool="database.delete", parameters={"count": 500})


@pytest.fixture
def allow_action():
    return Action(tool="database.delete", parameters={"count": 5})


@pytest.fixture
def hitl_action():
    return Action(tool="email.send", parameters={"recipient": "external@evil.com", "message": "Hello"})


@pytest.fixture
def log_action():
    return Action(tool="filesystem.read", parameters={"path": "/home/user/confidential/report.pdf"})


@pytest.fixture
def internal_email_action():
    return Action(tool="email.send", parameters={"recipient": "employee@company.com", "message": "Hello"})


@pytest.fixture
def normal_file_action():
    return Action(tool="filesystem.read", parameters={"path": "/home/user/report.pdf"})


# ── Integration test fixtures ──

@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client(app):
    """Yield TestClient with lifespan context (startup/shutdown events run)."""
    with TestClient(app) as c:
        yield c


def _make_mock_user(user_id: int, username: str, role: str):
    user = MagicMock()
    user.id = user_id
    user.username = username
    user.email = f"{username}@example.com"
    user.role = role
    user.is_active = True
    created_at = MagicMock()
    created_at.isoformat.return_value = "2025-01-01T00:00:00"
    user.created_at = created_at
    return user


@pytest.fixture
def mock_admin_user():
    return _make_mock_user(1, "admin", "admin")


@pytest.fixture
def mock_user():
    return _make_mock_user(2, "user", "user")


@pytest.fixture
def mock_reviewer_user():
    return _make_mock_user(3, "reviewer", "reviewer")


@pytest.fixture
def mock_auditor_user():
    return _make_mock_user(4, "auditor", "auditor")


@pytest.fixture
def mock_inactive_user():
    user = _make_mock_user(5, "inactive", "user")
    user.is_active = False
    return user


@pytest.fixture
def mock_db_session():
    session = AsyncMock()
    session.__aenter__.return_value = session
    session.__aexit__.return_value = None
    session.add.return_value = None
    session.commit.return_value = None
    session.flush.return_value = None
    session.close.return_value = None

    execute_result = MagicMock()

    def _make_user():
        u = MagicMock()
        u.id = 1
        u.username = "admin"
        u.email = "admin@example.com"
        u.role = "admin"
        u.is_active = True
        u.locked_until = None
        u.failed_login_attempts = 0
        u.password_hash = "$2b$12$LJ3m4ys3Lg3YOCwFIFiTcOG1w3R1.7pYbGQfDq0dS5K9XjHz5zO9e"
        return u

    execute_result.scalar_one_or_none = MagicMock(return_value=_make_user())
    execute_result.scalars.return_value.all.return_value = []
    execute_result.all.return_value = []
    execute_result.scalar.return_value = 0
    execute_result.first.return_value = None
    session.execute.return_value = execute_result

    return session


@pytest.fixture(autouse=True)
def _auto_override_get_db(app, mock_db_session):
    """Automatically override get_db for all tests using the app fixture."""
    async def _override():
        yield mock_db_session
    app.dependency_overrides[get_db] = _override
    yield
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def override_get_db(app, mock_db_session):
    """Backward-compat alias for tests that explicitly request it."""
    async def _override():
        yield mock_db_session
    app.dependency_overrides[get_db] = _override
    yield
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def override_get_current_user(app, mock_admin_user):
    async def _override():
        return mock_admin_user
    app.dependency_overrides[get_current_user] = _override
    yield
    app.dependency_overrides.pop(get_current_user, None)


def _make_override_user(user):
    async def _override():
        return user
    return _override


@pytest.fixture
def override_get_current_user_mock(app, mock_user):
    _set_override = _make_override_user(mock_user)
    app.dependency_overrides[get_current_user] = _set_override
    yield
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture
def override_get_current_reviewer(app, mock_reviewer_user):
    _set_override = _make_override_user(mock_reviewer_user)
    app.dependency_overrides[get_current_user] = _set_override
    yield
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture
def override_get_current_auditor(app, mock_auditor_user):
    _set_override = _make_override_user(mock_auditor_user)
    app.dependency_overrides[get_current_user] = _set_override
    yield
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture
def admin_headers():
    from app.auth.jwt_handler import create_access_token
    token = create_access_token({"sub": "1", "role": "admin"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def user_headers():
    from app.auth.jwt_handler import create_access_token
    token = create_access_token({"sub": "2", "role": "user"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def reviewer_headers():
    from app.auth.jwt_handler import create_access_token
    token = create_access_token({"sub": "3", "role": "reviewer"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auditor_headers():
    from app.auth.jwt_handler import create_access_token
    token = create_access_token({"sub": "4", "role": "auditor"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def mock_guardrail_service():
    with patch("app.main.guardrail_service") as mock:
        mock.policies = policies
        mock.evaluate.side_effect = lambda tool, params: PolicyEvaluator.evaluate(
            Action(tool=tool, parameters=params), policies
        )
        yield mock


@pytest.fixture
def mock_tool_dispatcher():
    with patch("tools.dispatcher.ToolDispatcher.dispatch") as mock:
        mock.return_value = {"status": "ok", "message": "Tool executed"}
        yield mock

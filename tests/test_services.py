import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

os.environ.setdefault("JWT_SECRET", "test-secret-for-testing")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("DATABASE_URL", "")
os.environ.setdefault("POLICIES_PATH", "policies/policies.yaml")


class TestAuthService:
    @pytest.mark.asyncio
    async def test_register_success(self):
        from app.services.auth_service import AuthService
        mock_db = AsyncMock()

        with patch("app.repositories.user_repository.UserRepository.get_by_username") as mock_get_user:
            mock_get_user.return_value = None
            with patch("app.repositories.user_repository.UserRepository.get_by_email") as mock_get_email:
                mock_get_email.return_value = None
                with patch("app.repositories.user_repository.UserRepository.create") as mock_create:
                    mock_user = MagicMock()
                    mock_user.id = 1
                    mock_user.username = "testuser"
                    mock_user.role = "user"
                    mock_create.return_value = mock_user

                    result = await AuthService.register(mock_db, "testuser", "test@example.com", "password123")
                    assert result.username == "testuser"

    @pytest.mark.asyncio
    async def test_register_duplicate_username(self):
        from app.services.auth_service import AuthService
        from fastapi import HTTPException
        mock_db = AsyncMock()

        with patch("app.repositories.user_repository.UserRepository.get_by_username") as mock_get:
            mock_get.return_value = MagicMock()
            with pytest.raises(HTTPException) as exc:
                await AuthService.register(mock_db, "existing", "test@example.com", "password123")
            assert exc.value.status_code == 409

    @pytest.mark.asyncio
    async def test_login_success(self):
        from app.services.auth_service import AuthService
        from app.auth.hashing import hash_password
        mock_db = AsyncMock()

        mock_user = MagicMock()
        mock_user.id = 1
        mock_user.username = "testuser"
        mock_user.role = "user"
        mock_user.is_active = True
        mock_user.failed_login_attempts = 0
        mock_user.locked_until = None
        mock_user.password_hash = hash_password("password123")

        with patch("app.repositories.user_repository.UserRepository.get_by_username") as mock_get:
            mock_get.return_value = mock_user
            with patch("app.auth.jwt_handler.create_access_token", return_value="test.jwt.token"):
                token = await AuthService.login(mock_db, "testuser", "password123")
                assert isinstance(token, str)
                assert len(token) > 0

    @pytest.mark.asyncio
    async def test_login_invalid_password(self):
        from app.services.auth_service import AuthService
        from fastapi import HTTPException
        from app.auth.hashing import hash_password
        mock_db = AsyncMock()

        mock_user = MagicMock()
        mock_user.id = 1
        mock_user.username = "testuser"
        mock_user.is_active = True
        mock_user.password_hash = hash_password("realpassword")
        mock_user.failed_login_attempts = 0
        mock_user.locked_until = None

        with patch("app.repositories.user_repository.UserRepository.get_by_username") as mock_get:
            mock_get.return_value = mock_user
            with pytest.raises(HTTPException) as exc:
                await AuthService.login(mock_db, "testuser", "wrongpass")
            assert exc.value.status_code == 401

    @pytest.mark.asyncio
    async def test_login_inactive_user(self):
        from app.services.auth_service import AuthService
        from fastapi import HTTPException
        from app.auth.hashing import hash_password
        mock_db = AsyncMock()

        mock_user = MagicMock()
        mock_user.username = "inactive"
        mock_user.is_active = False
        mock_user.password_hash = hash_password("password123")
        mock_user.failed_login_attempts = 0
        mock_user.locked_until = None

        with patch("app.repositories.user_repository.UserRepository.get_by_username") as mock_get:
            mock_get.return_value = mock_user
            with pytest.raises(HTTPException) as exc:
                await AuthService.login(mock_db, "inactive", "password123")
            assert exc.value.status_code == 401

    @pytest.mark.asyncio
    async def test_login_account_locked(self):
        from app.services.auth_service import AuthService
        from fastapi import HTTPException
        from app.auth.hashing import hash_password
        from datetime import datetime, timedelta, timezone
        mock_db = AsyncMock()

        mock_user = MagicMock()
        mock_user.username = "lockeduser"
        mock_user.is_active = True
        mock_user.password_hash = hash_password("password123")
        mock_user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)

        with patch("app.repositories.user_repository.UserRepository.get_by_username") as mock_get:
            mock_get.return_value = mock_user
            with pytest.raises(HTTPException) as exc:
                await AuthService.login(mock_db, "lockeduser", "password123")
            assert exc.value.status_code == 423


class TestNotificationService:
    @pytest.mark.asyncio
    async def test_notify_policy_blocked(self):
        from app.services.notification_service import NotificationService
        mock_db = AsyncMock()

        with patch("app.repositories.notification_repository.NotificationRepository.create") as mock_create:
            await NotificationService.notify_policy_blocked(
                mock_db, user_id=1, tool="database.delete",
                rule_id="delete_limit", reason="Too many",
            )
            assert mock_create.called

    @pytest.mark.asyncio
    async def test_notify_hitl_created(self):
        from app.services.notification_service import NotificationService
        mock_db = AsyncMock()

        with patch("app.repositories.notification_repository.NotificationRepository.create") as mock_create:
            await NotificationService.notify_hitl_created(
                mock_db, user_id=1, tool="email.send",
                request_id=42, reason="External email",
            )
            assert mock_create.called

    @pytest.mark.asyncio
    async def test_broadcast_to_admins(self):
        from app.services.notification_service import NotificationService
        mock_db = AsyncMock()

        with patch("app.repositories.user_repository.UserRepository.list") as mock_list:
            admin1 = MagicMock(id=1, role="admin")
            admin2 = MagicMock(id=2, role="admin")
            user = MagicMock(id=3, role="user")
            mock_list.return_value = [admin1, admin2, user]

            with patch("app.repositories.notification_repository.NotificationRepository.create") as mock_create:
                await NotificationService.broadcast_to_admins(
                    mock_db, type="test", title="Alert", message="Something",
                )
                assert mock_create.call_count == 2


class TestPolicyService:
    @pytest.mark.asyncio
    async def test_validate_policy_valid(self):
        from app.services.policy_service import PolicyValidationService
        valid_policy = {
            "rule_id": "test_rule",
            "tool": "database.delete",
            "condition": {"count": ">100"},
            "action": "block",
        }
        result = await PolicyValidationService.validate(valid_policy)
        assert result.valid is True
        assert len(result.errors) == 0

    @pytest.mark.asyncio
    async def test_validate_policy_missing_rule_id(self):
        from app.services.policy_service import PolicyValidationService
        invalid = {
            "tool": "database.delete",
            "condition": {"count": ">100"},
            "action": "block",
        }
        result = await PolicyValidationService.validate(invalid)
        assert result.valid is False
        assert len(result.errors) > 0

    @pytest.mark.asyncio
    async def test_validate_policy_bad_action(self):
        from app.services.policy_service import PolicyValidationService
        invalid = {
            "rule_id": "test_rule",
            "tool": "database.delete",
            "condition": {"count": ">100"},
            "action": "invalid_action",
        }
        result = await PolicyValidationService.validate(invalid)
        assert result.valid is False
        assert len(result.errors) > 0

    @pytest.mark.asyncio
    async def test_validate_policy_bad_tool(self):
        from app.services.policy_service import PolicyValidationService
        invalid = {
            "rule_id": "test_rule",
            "tool": "nonexistent.tool",
            "condition": {"count": ">100"},
            "action": "block",
        }
        result = await PolicyValidationService.validate(invalid)
        assert len(result.warnings) > 0  # unknown tool is a warning


class TestGuardrailServiceUnit:
    def test_reload_from_yaml(self):
        from app.services.guardrail_service import GuardrailService
        from unittest.mock import patch

        service = GuardrailService()
        count = service.reload_from_yaml()
        assert count > 0

    def test_lru_cache_hit(self):
        from app.services.guardrail_service import GuardrailService, LRUCache
        cache = LRUCache(10)
        cache.put("key1", "value1")
        assert cache.get("key1") == "value1"

    def test_lru_cache_miss(self):
        from app.services.guardrail_service import LRUCache
        cache = LRUCache(10)
        assert cache.get("nonexistent") is None

    def test_lru_cache_eviction(self):
        from app.services.guardrail_service import LRUCache
        cache = LRUCache(3)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.put("c", 3)
        cache.put("d", 4)
        assert cache.get("a") is None
        assert cache.get("d") == 4

    def test_lru_cache_move_to_end_on_get(self):
        from app.services.guardrail_service import LRUCache
        cache = LRUCache(3)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.put("c", 3)
        cache.get("a")
        cache.put("d", 4)
        assert cache.get("a") == 1
        assert cache.get("b") is None

    def test_reason_map_coverage(self):
        from app.services.guardrail_service import _reason_from_rule, REASON_MAP
        for rule_id in REASON_MAP:
            reason = _reason_from_rule(rule_id)
            assert reason is not None

    def test_policy_model_to_domain(self):
        from app.services.guardrail_service import _policy_model_to_domain
        mock_p = MagicMock()
        mock_p.rule_id = "test_rule"
        mock_p.tool = "database.delete"
        mock_p.condition = {"count": ">100"}
        mock_p.action = "block"

        policy = _policy_model_to_domain(mock_p)
        assert policy.id == "test_rule"
        assert policy.tool == "database.delete"
        assert policy.action == "block"


class TestToolExecutor:
    @pytest.mark.asyncio
    async def test_tool_executor_allow(self):
        from app.agent.tool_executor import ToolExecutor
        from app.services.guardrail_service import GuardrailService

        mock_guardrail = MagicMock(spec=GuardrailService)
        eval_result = MagicMock()
        eval_result.outcome = "allow"
        eval_result.matched_rule = None
        eval_result.explanation = None
        mock_guardrail.evaluate.return_value = eval_result

        mock_db = AsyncMock()

        executor = ToolExecutor(mock_guardrail)

        with patch("tools.dispatcher.ToolDispatcher.dispatch") as mock_dispatch:
            mock_dispatch.return_value = {"status": "ok"}
            result = await executor.execute("database.delete", {"count": 5}, mock_db)
            assert result["decision"] == "allow"
            assert result["status"] == "executed"

    @pytest.mark.asyncio
    async def test_tool_executor_block(self):
        from app.agent.tool_executor import ToolExecutor
        from app.services.guardrail_service import GuardrailService

        mock_guardrail = MagicMock(spec=GuardrailService)
        eval_result = MagicMock()
        eval_result.outcome = "block"
        eval_result.matched_rule = "delete_limit"
        eval_result.explanation = "Too many deletes"
        mock_guardrail.evaluate.return_value = eval_result

        mock_db = AsyncMock()

        executor = ToolExecutor(mock_guardrail)
        result = await executor.execute("database.delete", {"count": 500}, mock_db)
        assert result["decision"] == "block"
        assert result["status"] == "blocked"


class TestAgentService:
    def test_agent_service_init(self):
        from app.agent.agent import AgentService
        service = AgentService(MagicMock())
        assert service.guardrail_service is not None
        assert service.tool_executor is not None

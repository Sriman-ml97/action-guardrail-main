import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import select

from app.database.base import Base
from app.models.user import User
from app.models.audit import AuditLog
from app.models.hitl import HITLRequest
from app.models.policy import PolicyModel
from app.models.policy_version import PolicyVersion
from app.models.notification import Notification
from app.repositories.user_repository import UserRepository
from app.repositories.audit_repository import AuditRepository
from app.repositories.hitl_repository import HITLRepository
from app.repositories.policy_repository import PolicyRepository
from app.repositories.notification_repository import NotificationRepository


@pytest.fixture
async def sqlite_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(sqlite_engine):
    factory = async_sessionmaker(sqlite_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session


@pytest.mark.asyncio
class TestAuditRepository:
    async def test_create_audit_entry(self, db_session):
        entry = await AuditRepository.create(
            db_session,
            tool="database.delete",
            parameters={"count": 500},
            decision="block",
            matched_rule="delete_limit",
            execution_status="blocked",
            reason="Delete exceeds threshold",
        )
        assert entry.id is not None
        assert entry.tool == "database.delete"
        assert entry.decision == "block"
        assert entry.matched_rule == "delete_limit"
        assert entry.reason == "Delete exceeds threshold"

    async def test_list_audit_entries(self, db_session):
        await AuditRepository.create(db_session, tool="db.delete", parameters={}, decision="block")
        await AuditRepository.create(db_session, tool="email.send", parameters={}, decision="allow")

        items, total = await AuditRepository.list(db_session)
        assert total == 2
        assert len(items) == 2

    async def test_list_audit_pagination(self, db_session):
        for i in range(5):
            await AuditRepository.create(db_session, tool=f"tool.{i}", parameters={}, decision="allow")

        items, total = await AuditRepository.list(db_session, page=1, page_size=2)
        assert total == 5
        assert len(items) == 2

    async def test_list_audit_filter_by_decision(self, db_session):
        await AuditRepository.create(db_session, tool="db.delete", parameters={}, decision="block")
        await AuditRepository.create(db_session, tool="email.send", parameters={}, decision="allow")

        items, total = await AuditRepository.list(db_session, decision="block")
        assert total == 1
        assert items[0].decision == "block"

    async def test_list_audit_filter_by_tool(self, db_session):
        await AuditRepository.create(db_session, tool="db.delete", parameters={}, decision="block")
        await AuditRepository.create(db_session, tool="email.send", parameters={}, decision="allow")

        items, total = await AuditRepository.list(db_session, tool="db.delete")
        assert total == 1

    async def test_get_audit_entry(self, db_session):
        created = await AuditRepository.create(db_session, tool="test.tool", parameters={}, decision="allow")
        fetched = await AuditRepository.get(db_session, created.id)
        assert fetched is not None
        assert fetched.id == created.id

    async def test_get_audit_entry_not_found(self, db_session):
        fetched = await AuditRepository.get(db_session, 999)
        assert fetched is None

    async def test_get_decisions_list(self, db_session):
        await AuditRepository.create(db_session, tool="t1", parameters={}, decision="block")
        await AuditRepository.create(db_session, tool="t2", parameters={}, decision="allow")
        decisions = await AuditRepository.get_decisions_list(db_session)
        assert sorted(decisions) == ["allow", "block"]

    async def test_get_tools_list(self, db_session):
        await AuditRepository.create(db_session, tool="db.delete", parameters={}, decision="block")
        await AuditRepository.create(db_session, tool="email.send", parameters={}, decision="allow")
        tools = await AuditRepository.get_tools_list(db_session)
        assert sorted(tools) == ["db.delete", "email.send"]

    async def test_export_csv(self, db_session):
        await AuditRepository.create(db_session, tool="db.delete", parameters={"count": 5}, decision="block")
        csv_output = await AuditRepository.export_csv(db_session)
        assert "id,timestamp,tool,parameters,decision,matched_rule,reason" in csv_output
        assert "db.delete" in csv_output

    async def test_export_json(self, db_session):
        await AuditRepository.create(db_session, tool="db.delete", parameters={"count": 5}, decision="block")
        json_output = await AuditRepository.export_json(db_session)
        assert "db.delete" in json_output
        assert '"decision": "block"' in json_output


@pytest.mark.asyncio
class TestUserRepository:
    async def test_create_user(self, db_session):
        user = await UserRepository.create(db_session, "testuser", "test@example.com", "hashed_pw", "user")
        assert user.id is not None
        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert user.role == "user"
        assert user.is_active is True

    async def test_get_by_username(self, db_session):
        await UserRepository.create(db_session, "testuser", "test@example.com", "hashed", "user")
        user = await UserRepository.get_by_username(db_session, "testuser")
        assert user is not None
        assert user.username == "testuser"

    async def test_get_by_username_not_found(self, db_session):
        user = await UserRepository.get_by_username(db_session, "nonexistent")
        assert user is None

    async def test_get_by_email(self, db_session):
        await UserRepository.create(db_session, "testuser", "test@example.com", "hashed", "user")
        user = await UserRepository.get_by_email(db_session, "test@example.com")
        assert user is not None
        assert user.email == "test@example.com"

    async def test_get_by_email_not_found(self, db_session):
        user = await UserRepository.get_by_email(db_session, "none@example.com")
        assert user is None

    async def test_get_by_id(self, db_session):
        created = await UserRepository.create(db_session, "testuser", "test@example.com", "hashed", "user")
        user = await UserRepository.get_by_id(db_session, created.id)
        assert user is not None
        assert user.id == created.id

    async def test_get_by_id_not_found(self, db_session):
        user = await UserRepository.get_by_id(db_session, 999)
        assert user is None

    async def test_list_users(self, db_session):
        await UserRepository.create(db_session, "user1", "u1@example.com", "hash", "user")
        await UserRepository.create(db_session, "user2", "u2@example.com", "hash", "admin")
        users = await UserRepository.list(db_session)
        assert len(users) == 2

    async def test_create_admin_role(self, db_session):
        user = await UserRepository.create(db_session, "admin", "admin@example.com", "hashed", "admin")
        assert user.role == "admin"


@pytest.mark.asyncio
class TestPolicyRepository:
    async def test_create_policy(self, db_session):
        policy = await PolicyRepository.create(db_session, {
            "rule_id": "test_rule",
            "tool": "database.delete",
            "condition": {"count": ">100"},
            "action": "block",
        })
        assert policy.id is not None
        assert policy.rule_id == "test_rule"
        assert policy.version == 1

    async def test_get_policy(self, db_session):
        created = await PolicyRepository.create(db_session, {
            "rule_id": "test_rule",
            "tool": "database.delete",
            "condition": {"count": ">100"},
            "action": "block",
        })
        fetched = await PolicyRepository.get(db_session, created.id)
        assert fetched is not None
        assert fetched.rule_id == "test_rule"

    async def test_get_policy_not_found(self, db_session):
        fetched = await PolicyRepository.get(db_session, 999)
        assert fetched is None

    async def test_get_by_rule_id(self, db_session):
        await PolicyRepository.create(db_session, {
            "rule_id": "test_rule",
            "tool": "database.delete",
            "condition": {},
            "action": "block",
        })
        fetched = await PolicyRepository.get_by_rule_id(db_session, "test_rule")
        assert fetched is not None

    async def test_get_by_rule_id_not_found(self, db_session):
        fetched = await PolicyRepository.get_by_rule_id(db_session, "nonexistent")
        assert fetched is None

    async def test_list_policies(self, db_session):
        await PolicyRepository.create(db_session, {"rule_id": "r1", "tool": "db", "condition": {}, "action": "block"})
        await PolicyRepository.create(db_session, {"rule_id": "r2", "tool": "email", "condition": {}, "action": "allow"})
        items, total = await PolicyRepository.list(db_session)
        assert total == 2
        assert len(items) == 2

    async def test_list_policies_filter_tool(self, db_session):
        await PolicyRepository.create(db_session, {"rule_id": "r1", "tool": "db", "condition": {}, "action": "block"})
        await PolicyRepository.create(db_session, {"rule_id": "r2", "tool": "email", "condition": {}, "action": "allow"})
        items, total = await PolicyRepository.list(db_session, tool="db")
        assert total == 1

    async def test_list_policies_search(self, db_session):
        await PolicyRepository.create(db_session, {"rule_id": "delete_limit", "tool": "db", "condition": {}, "action": "block"})
        items, total = await PolicyRepository.list(db_session, search="delete")
        assert total == 1

    async def test_update_policy(self, db_session):
        created = await PolicyRepository.create(db_session, {
            "rule_id": "test_rule",
            "tool": "database.delete",
            "condition": {"count": ">100"},
            "action": "block",
        })
        updated = await PolicyRepository.update(db_session, created, {
            "description": "Updated description",
            "action": "log_and_allow",
        })
        assert updated.description == "Updated description"
        assert updated.action == "log_and_allow"
        assert updated.version == 2

    async def test_delete_policy(self, db_session):
        created = await PolicyRepository.create(db_session, {
            "rule_id": "to_delete",
            "tool": "db",
            "condition": {},
            "action": "block",
        })
        await PolicyRepository.delete(db_session, created)
        fetched = await PolicyRepository.get(db_session, created.id)
        assert fetched is None

    async def test_get_tools_list(self, db_session):
        await PolicyRepository.create(db_session, {"rule_id": "r1", "tool": "db", "condition": {}, "action": "block"})
        await PolicyRepository.create(db_session, {"rule_id": "r2", "tool": "email", "condition": {}, "action": "allow"})
        tools = await PolicyRepository.get_tools_list(db_session)
        assert sorted(tools) == ["db", "email"]

    async def test_get_categories_list(self, db_session):
        await PolicyRepository.create(db_session, {
            "rule_id": "r1", "tool": "db", "condition": {}, "action": "block", "category": "security",
        })
        categories = await PolicyRepository.get_categories_list(db_session)
        assert categories == ["security"]

    async def test_create_policy_creates_version(self, db_session):
        created = await PolicyRepository.create(db_session, {
            "rule_id": "version_test",
            "tool": "database.delete",
            "condition": {"count": ">100"},
            "action": "block",
        })
        versions = await PolicyRepository.get_versions(db_session, created.id)
        assert len(versions) == 1
        assert versions[0].version == 1

    async def test_update_creates_new_version(self, db_session):
        created = await PolicyRepository.create(db_session, {
            "rule_id": "v_test",
            "tool": "db", "condition": {}, "action": "block",
        })
        await PolicyRepository.update(db_session, created, {"action": "allow"})
        versions = await PolicyRepository.get_versions(db_session, created.id)
        assert len(versions) == 2


@pytest.mark.asyncio
class TestHITLRepository:
    async def test_create_hitl(self, db_session):
        entry = await HITLRepository.create(
            db_session,
            tool="email.send",
            parameters={"recipient": "external@evil.com", "message": "Hello"},
            reason="External email requires human approval",
        )
        assert entry.id is not None
        assert entry.status == "pending"
        assert entry.tool == "email.send"

    async def test_get_hitl(self, db_session):
        created = await HITLRepository.create(db_session, tool="test", parameters={})
        fetched = await HITLRepository.get(db_session, created.id)
        assert fetched is not None
        assert fetched.id == created.id

    async def test_get_hitl_not_found(self, db_session):
        fetched = await HITLRepository.get(db_session, 999)
        assert fetched is None

    async def test_list_pending(self, db_session):
        await HITLRepository.create(db_session, tool="tool1", parameters={})
        await HITLRepository.create(db_session, tool="tool2", parameters={})
        pending = await HITLRepository.list_pending(db_session)
        assert len(pending) == 2

    async def test_approve_hitl(self, db_session):
        created = await HITLRepository.create(db_session, tool="email.send", parameters={})
        approved = await HITLRepository.approve(db_session, created.id, reviewer="admin")
        assert approved is not None
        assert approved.status == "approved"
        assert approved.decision == "approved"
        assert approved.reviewer == "admin"
        assert approved.reviewed_at is not None

    async def test_approve_not_found(self, db_session):
        result = await HITLRepository.approve(db_session, 999)
        assert result is None

    async def test_reject_hitl(self, db_session):
        created = await HITLRepository.create(db_session, tool="email.send", parameters={})
        rejected = await HITLRepository.reject(db_session, created.id, reviewer="admin")
        assert rejected is not None
        assert rejected.status == "rejected"
        assert rejected.decision == "rejected"

    async def test_reject_not_found(self, db_session):
        result = await HITLRepository.reject(db_session, 999)
        assert result is None

    async def test_approve_only_pending(self, db_session):
        created = await HITLRepository.create(db_session, tool="test", parameters={})
        await HITLRepository.approve(db_session, created.id)

        pending = await HITLRepository.list_pending(db_session)
        assert len(pending) == 0


@pytest.mark.asyncio
class TestNotificationRepository:
    async def test_create_notification(self, db_session):
        notif = await NotificationRepository.create(
            db_session,
            user_id=1,
            type="info",
            title="Test Notification",
            message="This is a test",
        )
        assert notif.id is not None
        assert notif.user_id == 1
        assert notif.read is False

    async def test_list_by_user(self, db_session):
        await NotificationRepository.create(db_session, 1, "info", "T1", "M1")
        await NotificationRepository.create(db_session, 1, "info", "T2", "M2")
        await NotificationRepository.create(db_session, 2, "info", "T3", "M3")

        notifs = await NotificationRepository.list_by_user(db_session, 1)
        assert len(notifs) == 2

    async def test_unread_count(self, db_session):
        await NotificationRepository.create(db_session, 1, "info", "T1", "M1")
        await NotificationRepository.create(db_session, 1, "info", "T2", "M2")
        count = await NotificationRepository.unread_count(db_session, 1)
        assert count == 2

    async def test_mark_read(self, db_session):
        notif = await NotificationRepository.create(db_session, 1, "info", "T1", "M1")
        result = await NotificationRepository.mark_read(db_session, notif.id, 1)
        assert result is not None
        assert result.read is True

    async def test_mark_read_wrong_user(self, db_session):
        notif = await NotificationRepository.create(db_session, 1, "info", "T1", "M1")
        result = await NotificationRepository.mark_read(db_session, notif.id, 2)
        assert result is None

    async def test_mark_read_not_found(self, db_session):
        result = await NotificationRepository.mark_read(db_session, 999, 1)
        assert result is None

    async def test_mark_all_read(self, db_session):
        n1 = await NotificationRepository.create(db_session, 1, "info", "T1", "M1")
        n2 = await NotificationRepository.create(db_session, 1, "info", "T2", "M2")
        await NotificationRepository.mark_all_read(db_session, 1)

        count = await NotificationRepository.unread_count(db_session, 1)
        assert count == 0

    async def test_mark_all_read_only_own(self, db_session):
        await NotificationRepository.create(db_session, 1, "info", "T1", "M1")
        await NotificationRepository.create(db_session, 2, "info", "T2", "M2")
        await NotificationRepository.mark_all_read(db_session, 1)

        count2 = await NotificationRepository.unread_count(db_session, 2)
        assert count2 == 1

"""Add performance indexes for audit_logs table

Revision ID: 004
Revises: 003
Create Date: 2026-07-30
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index("ix_audit_logs_timestamp_desc", "audit_logs", ["timestamp"], postgresql_using="btree")
    op.create_index("ix_audit_logs_decision", "audit_logs", ["decision"])
    op.create_index("ix_audit_logs_tool", "audit_logs", ["tool"])
    op.create_index("ix_audit_logs_username", "audit_logs", ["username"])
    op.create_index("ix_audit_logs_matched_rule", "audit_logs", ["matched_rule"])
    op.create_index("ix_audit_logs_decision_timestamp", "audit_logs", ["decision", sa.text("timestamp DESC")])


def downgrade() -> None:
    op.drop_index("ix_audit_logs_decision_timestamp")
    op.drop_index("ix_audit_logs_matched_rule")
    op.drop_index("ix_audit_logs_username")
    op.drop_index("ix_audit_logs_tool")
    op.drop_index("ix_audit_logs_decision")
    op.drop_index("ix_audit_logs_timestamp_desc")

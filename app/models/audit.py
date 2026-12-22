from sqlalchemy import Column, Integer, String, DateTime, JSON, func, Text, Index
from app.database.base import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    tool = Column(String(255), nullable=False)
    parameters = Column(JSON, nullable=False)
    decision = Column(String(50), nullable=False)
    matched_rule = Column(String(255), nullable=True)
    hitl_status = Column(String(50), nullable=True)
    execution_status = Column(String(50), nullable=True)
    reason = Column(String(500), nullable=True)
    explanation = Column(Text, nullable=True)
    user_id = Column(Integer, nullable=True)
    username = Column(String(150), nullable=True)
    latency_ms = Column(Integer, nullable=True)

    __table_args__ = (
        Index("ix_audit_logs_timestamp_desc", timestamp.desc()),
        Index("ix_audit_logs_decision", decision),
        Index("ix_audit_logs_tool", tool),
        Index("ix_audit_logs_username", username),
        Index("ix_audit_logs_matched_rule", matched_rule),
        Index("ix_audit_logs_decision_timestamp", decision, timestamp.desc()),
    )

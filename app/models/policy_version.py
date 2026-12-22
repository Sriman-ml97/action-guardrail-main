from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, ForeignKey, func, Text
from app.database.base import Base


class PolicyVersion(Base):
    __tablename__ = "policy_versions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    policy_id = Column(Integer, ForeignKey("policies.id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    rule_id = Column(String(255), nullable=False)
    tool = Column(String(255), nullable=False)
    condition = Column(JSON, nullable=False)
    action = Column(String(50), nullable=False)
    enabled = Column(Boolean, default=True)
    description = Column(Text, nullable=True)
    tags = Column(JSON, nullable=True)
    category = Column(String(100), nullable=True)
    created_by = Column(String(255), nullable=True)
    change_comment = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

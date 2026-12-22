from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, func, Text
from app.database.base import Base


class PolicyModel(Base):
    __tablename__ = "policies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    rule_id = Column(String(255), nullable=False, unique=True)
    tool = Column(String(255), nullable=False)
    condition = Column(JSON, nullable=False)
    action = Column(String(50), nullable=False)
    enabled = Column(Boolean, default=True, nullable=False)
    version = Column(Integer, default=1, nullable=False)
    description = Column(Text, nullable=True)
    tags = Column(JSON, nullable=True)
    category = Column(String(100), nullable=True)
    created_by = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

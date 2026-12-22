from sqlalchemy import Column, Integer, String, DateTime, JSON, func
from app.database.base import Base


class HITLRequest(Base):
    __tablename__ = "hitl_requests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tool = Column(String(255), nullable=False)
    parameters = Column(JSON, nullable=False)
    status = Column(String(50), nullable=False, default="pending")
    reason = Column(String(500), nullable=True)
    requested_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewer = Column(String(255), nullable=True)
    decision = Column(String(50), nullable=True)

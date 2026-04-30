import enum

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..database import Base


class TaskType(str, enum.Enum):
    send_connection = "send_connection"
    scrape_leads = "scrape_leads"


class TaskStatus(str, enum.Enum):
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"
    failed = "failed"
    skipped = "skipped"


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    type = Column(Enum(TaskType), default=TaskType.send_connection)
    status = Column(Enum(TaskStatus), default=TaskStatus.pending)
    chunk_id = Column(Integer, default=0)
    payload = Column(JSON, default={})
    error_message = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    campaign = relationship("Campaign", back_populates="tasks")
    lead = relationship("Lead", back_populates="tasks")

import enum

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..database import Base


class LeadStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    skipped = "skipped"
    sent = "sent"
    accepted = "accepted"
    failed = "failed"


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    name = Column(String)
    profile_url = Column(String, nullable=False)
    headline = Column(String)
    location = Column(String)
    industry = Column(String)
    status = Column(Enum(LeadStatus), default=LeadStatus.pending)
    connection_message = Column(Text)
    sent_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    campaign = relationship("Campaign", back_populates="leads")
    tasks = relationship("Task", back_populates="lead")

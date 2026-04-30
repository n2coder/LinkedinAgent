import enum

from sqlalchemy import Column, Date, DateTime, Enum, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..database import Base


class CampaignStatus(str, enum.Enum):
    draft = "draft"
    active = "active"
    paused = "paused"
    completed = "completed"


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, nullable=False, default="default")
    name = Column(String, nullable=False)
    keywords = Column(String)
    location = Column(String)
    industry = Column(String)
    experience_level = Column(String)
    daily_limit = Column(Integer, default=25)
    sent_today = Column(Integer, default=0)
    last_reset_date = Column(Date, nullable=True)
    status = Column(Enum(CampaignStatus), default=CampaignStatus.draft)
    search_url = Column(String)
    broad_url = Column(String)
    boolean_query = Column(String)
    search_tips = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    leads = relationship("Lead", back_populates="campaign", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="campaign", cascade="all, delete-orphan")
    execution_logs = relationship("ExecutionLog", back_populates="campaign", cascade="all, delete-orphan")

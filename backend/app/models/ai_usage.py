import enum

from sqlalchemy import Column, Date, DateTime, Enum, Float, Integer, String
from sqlalchemy.sql import func

from ..database import Base


class AIActionType(str, enum.Enum):
    generate_boolean_query = "generate_boolean_query"
    generate_connection_message = "generate_connection_message"
    generate_messages_bulk = "generate_messages_bulk"


class AIUsage(Base):
    """Tracks OpenAI API usage per user per day for cost control."""
    __tablename__ = "ai_usage"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    action_type = Column(Enum(AIActionType), nullable=False)
    tokens_prompt = Column(Integer, default=0)
    tokens_completion = Column(Integer, default=0)
    model = Column(String, default="gpt-4o-mini")
    cost_estimate = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    usage_date = Column(Date, nullable=False, index=True)

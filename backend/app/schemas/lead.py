from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from ..models.lead import LeadStatus


class LeadCreate(BaseModel):
    campaign_id: int
    name: Optional[str] = None
    profile_url: str
    headline: Optional[str] = None
    location: Optional[str] = None
    industry: Optional[str] = None


class LeadUpdate(BaseModel):
    status: Optional[LeadStatus] = None
    connection_message: Optional[str] = None


class LeadResponse(BaseModel):
    id: int
    campaign_id: int
    name: Optional[str]
    profile_url: str
    headline: Optional[str]
    location: Optional[str]
    industry: Optional[str]
    status: LeadStatus
    connection_message: Optional[str]
    sent_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class BulkLeadCreate(BaseModel):
    campaign_id: int
    leads: list[LeadCreate]


class ApproveBatchRequest(BaseModel):
    campaign_id: int
    lead_ids: list[int]


class GenerateMessageRequest(BaseModel):
    lead_id: int

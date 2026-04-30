from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from ..models.campaign import CampaignStatus


class CampaignCreate(BaseModel):
    name: str
    keywords: str
    location: Optional[str] = None
    industry: Optional[str] = None
    experience_level: Optional[str] = None
    daily_limit: int = 25


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    keywords: Optional[str] = None
    location: Optional[str] = None
    industry: Optional[str] = None
    experience_level: Optional[str] = None
    daily_limit: Optional[int] = None
    status: Optional[CampaignStatus] = None


class CampaignResponse(BaseModel):
    id: int
    user_id: str
    name: str
    keywords: Optional[str]
    location: Optional[str]
    industry: Optional[str]
    experience_level: Optional[str]
    daily_limit: int
    sent_today: int
    status: CampaignStatus
    search_url: Optional[str]
    broad_url: Optional[str]
    boolean_query: Optional[str]
    search_tips: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class GenerateQueryRequest(BaseModel):
    campaign_id: int

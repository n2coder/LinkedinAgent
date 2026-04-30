from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.campaign import Campaign, CampaignStatus
from ..models.user import User
from ..schemas.campaign import CampaignCreate, CampaignResponse, CampaignUpdate
from ..services.ai_service import BudgetExceededError, generate_boolean_query
from ..services.auth_service import get_current_user
from ..services.agent_auth import verify_agent_key_only

router = APIRouter(prefix="/campaigns", tags=["campaigns"])


@router.post("/", response_model=CampaignResponse)
async def create_campaign(
    data: CampaignCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    campaign = Campaign(**data.model_dump(), user_id=str(current_user.id))
    db.add(campaign)
    await db.commit()
    await db.refresh(campaign)
    return campaign


@router.get("/", response_model=list[CampaignResponse])
async def list_campaigns(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Campaign)
        .where(Campaign.user_id == str(current_user.id))
        .order_by(Campaign.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{campaign_id}", response_model=CampaignResponse)
async def get_campaign(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.user_id == str(current_user.id),
        )
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


@router.patch("/{campaign_id}", response_model=CampaignResponse)
async def update_campaign(
    campaign_id: int,
    data: CampaignUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.user_id == str(current_user.id),
        )
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(campaign, field, value)

    await db.commit()
    await db.refresh(campaign)
    return campaign


@router.post("/{campaign_id}/generate-query", response_model=CampaignResponse)
async def generate_query(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.user_id == str(current_user.id),
        )
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    try:
        ai_result = await generate_boolean_query(
            user_id=current_user.id,
            db=db,
            keywords=campaign.keywords or "",
            location=campaign.location,
            industry=campaign.industry,
            experience_level=campaign.experience_level,
        )
        campaign.boolean_query = ai_result.get("boolean_query")
        campaign.search_url = ai_result.get("search_url")
        campaign.broad_url = ai_result.get("broad_url")
        campaign.search_tips = ai_result.get("tips")
        await db.commit()
        await db.refresh(campaign)
    except BudgetExceededError as e:
        raise HTTPException(status_code=429, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {str(e)}")

    return campaign


@router.post("/{campaign_id}/activate", response_model=CampaignResponse)
async def activate_campaign(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.user_id == str(current_user.id),
        )
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    campaign.status = CampaignStatus.active
    await db.commit()
    await db.refresh(campaign)
    return campaign


@router.post("/{campaign_id}/pause", response_model=CampaignResponse)
async def pause_campaign(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.user_id == str(current_user.id),
        )
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    campaign.status = CampaignStatus.paused
    await db.commit()
    await db.refresh(campaign)
    return campaign


@router.post("/{campaign_id}/resume", response_model=CampaignResponse)
async def resume_campaign(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.user_id == str(current_user.id),
        )
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    campaign.status = CampaignStatus.active
    await db.commit()
    await db.refresh(campaign)
    return campaign


@router.post("/{campaign_id}/start-scrape", response_model=dict)
async def start_scrape(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a scrape_leads task so the local agent scrapes the search URL."""
    from ..models.task import Task, TaskType, TaskStatus

    result = await db.execute(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.user_id == str(current_user.id),
        )
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    if not campaign.search_url:
        raise HTTPException(status_code=400, detail="Generate a search query first")

    task = Task(
        campaign_id=campaign_id,
        type=TaskType.scrape_leads,
        status=TaskStatus.pending,
        payload={"search_url": campaign.search_url, "max_leads": campaign.daily_limit or 25},
    )
    db.add(task)
    await db.commit()
    return {"message": "Scrape task created — start the local agent to begin", "task_id": task.id}


@router.post("/{campaign_id}/save-scraped-leads", response_model=dict)
async def save_scraped_leads(
    campaign_id: int,
    data: dict,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(verify_agent_key_only),
):
    """Local agent posts scraped profiles here. Auto-generates AI messages."""
    from ..models.lead import Lead, LeadStatus
    from ..services.ai_service import BudgetExceededError, generate_connection_message
    from sqlalchemy import select as sa_select

    # Find the campaign owner to track usage
    camp_result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = camp_result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    owner_user_id = int(campaign.user_id) if campaign.user_id and campaign.user_id.isdigit() else 0

    leads_data: list[dict] = data.get("leads", [])
    if not leads_data:
        return {"saved": 0}

    saved = 0
    for item in leads_data:
        profile_url = item.get("profile_url", "").strip()
        if not profile_url:
            continue

        # Skip duplicates within this campaign
        existing = await db.execute(
            sa_select(Lead).where(
                Lead.campaign_id == campaign_id,
                Lead.profile_url == profile_url,
            )
        )
        if existing.scalar_one_or_none():
            continue

        # Generate personalized message via AI (with cost tracking)
        message = None
        if owner_user_id > 0:
            try:
                message = await generate_connection_message(
                    user_id=owner_user_id,
                    db=db,
                    name=item.get("name"),
                    headline=item.get("headline"),
                    industry=item.get("industry"),
                )
            except (BudgetExceededError, Exception):
                pass

        lead = Lead(
            campaign_id=campaign_id,
            profile_url=profile_url,
            name=item.get("name"),
            headline=item.get("headline"),
            location=item.get("location"),
            status=LeadStatus.pending,
            connection_message=message,
        )
        db.add(lead)
        saved += 1

    await db.commit()
    msg = f"Scraped and saved {saved} leads"
    if saved > 0:
        msg += " with AI-generated messages"
    return {"saved": saved, "message": msg}


@router.delete("/{campaign_id}")
async def delete_campaign(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.user_id == str(current_user.id),
        )
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    await db.delete(campaign)
    await db.commit()
    return {"message": "Deleted"}

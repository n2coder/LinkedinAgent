import csv
import io

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.lead import Lead, LeadStatus
from ..models.user import User
from ..schemas.lead import (
    ApproveBatchRequest,
    BulkLeadCreate,
    LeadCreate,
    LeadResponse,
    LeadUpdate,
)
from ..services.ai_service import BudgetExceededError, generate_connection_message
from ..services.auth_service import get_current_user
from ..services.task_service import create_tasks_for_approved_leads

router = APIRouter(prefix="/leads", tags=["leads"])


@router.post("/", response_model=LeadResponse)
async def create_lead(
    data: LeadCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    lead = Lead(**data.model_dump())
    db.add(lead)
    await db.commit()
    await db.refresh(lead)
    return lead


@router.post("/bulk", response_model=list[LeadResponse])
async def create_leads_bulk(
    data: BulkLeadCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    leads = []
    for lead_data in data.leads:
        lead = Lead(**lead_data.model_dump())
        db.add(lead)
        leads.append(lead)
    await db.commit()
    for lead in leads:
        await db.refresh(lead)
    return leads


@router.get("/campaign/{campaign_id}", response_model=list[LeadResponse])
async def get_leads_by_campaign(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Lead)
        .where(Lead.campaign_id == campaign_id)
        .order_by(Lead.created_at.desc())
    )
    return result.scalars().all()


@router.patch("/{lead_id}", response_model=LeadResponse)
async def update_lead(
    lead_id: int,
    data: LeadUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Lead).where(Lead.id == lead_id))
    lead = result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(lead, field, value)

    await db.commit()
    await db.refresh(lead)
    return lead


@router.post("/approve-batch", response_model=dict)
async def approve_batch(
    data: ApproveBatchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Approve a batch (20-25) of leads — tasks will be chunked 3-5 for execution."""
    result = await db.execute(
        select(Lead).where(
            Lead.id.in_(data.lead_ids),
            Lead.campaign_id == data.campaign_id,
        )
    )
    leads = result.scalars().all()

    for lead in leads:
        lead.status = LeadStatus.approved

    await db.commit()

    tasks = await create_tasks_for_approved_leads(
        db, data.campaign_id, [l.id for l in leads]
    )

    return {
        "approved": len(leads),
        "tasks_created": len(tasks),
        "message": f"Approved {len(leads)} leads. Tasks chunked for execution.",
    }


@router.post("/{lead_id}/generate-message", response_model=dict)
async def generate_message(
    lead_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Lead).where(Lead.id == lead_id))
    lead = result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    try:
        message = await generate_connection_message(
            user_id=current_user.id,
            db=db,
            name=lead.name,
            headline=lead.headline,
            industry=lead.industry,
        )
        lead.connection_message = message
        await db.commit()
    except BudgetExceededError as e:
        raise HTTPException(status_code=429, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {str(e)}")

    return {"message": message}


@router.get("/campaign/{campaign_id}/export")
async def export_leads_csv(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Download all leads for a campaign as a CSV file."""
    result = await db.execute(
        select(Lead)
        .where(Lead.campaign_id == campaign_id)
        .order_by(Lead.created_at.asc())
    )
    leads = result.scalars().all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "name", "headline", "location", "profile_url", "status", "sent_at", "connection_message"])
    for lead in leads:
        writer.writerow([
            lead.id,
            lead.name or "",
            lead.headline or "",
            lead.location or "",
            lead.profile_url,
            lead.status,
            lead.sent_at.isoformat() if lead.sent_at else "",
            lead.connection_message or "",
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=leads-campaign-{campaign_id}.csv"},
    )


@router.post("/campaign/{campaign_id}/generate-messages-bulk", response_model=dict)
async def generate_messages_bulk(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate personalized messages for all pending leads in a campaign.
    Enforces configurable batch limit to control costs."""
    from ..config import settings as app_settings

    result = await db.execute(
        select(Lead).where(
            Lead.campaign_id == campaign_id,
            Lead.status == LeadStatus.pending,
            Lead.connection_message.is_(None),
        )
    )
    leads = result.scalars().all()

    # Enforce batch size limit
    max_batch = app_settings.OPENAI_MAX_MESSAGES_PER_BATCH
    if len(leads) > max_batch:
        leads = leads[:max_batch]

    count = 0
    errors = 0
    for lead in leads:
        try:
            message = await generate_connection_message(
                user_id=current_user.id,
                db=db,
                name=lead.name,
                headline=lead.headline,
                industry=lead.industry,
            )
            lead.connection_message = message
            count += 1
        except BudgetExceededError:
            errors += 1
            break  # Stop generating if budget exceeded
        except Exception:
            errors += 1
            pass

    await db.commit()
    return {"generated": count, "errors": errors, "limited_by_budget": errors > 0}

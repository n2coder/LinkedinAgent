from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.campaign import Campaign
from ..models.lead import Lead
from ..models.task import Task, TaskStatus
from ..models.execution_log import ExecutionLog
from ..models.user import User
from ..schemas.task import PendingTasksResponse, TaskResponse, TaskUpdate
from ..services.agent_auth import verify_agent_key_only, verify_agent_or_user
from ..services.auth_service import get_current_user
from ..services.task_service import _reset_daily_if_needed, get_next_chunk, log_action, mark_task_complete

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/pending", response_model=PendingTasksResponse)
async def get_pending_tasks(
    campaign_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    auth: User | dict = Depends(verify_agent_or_user),
):
    """Local agent calls this to pull the next chunk of tasks.
    Accepts either X-Agent-Key header (local agent) or Bearer JWT (browser)."""
    from ..models.campaign import CampaignStatus

    # Determine user_id filter: if agent mode, no user filter; if user mode, filter by user
    if isinstance(auth, dict) and auth.get("mode") == "agent":
        user_id_filter = None
    else:
        user_id_filter = str(auth.id)

    if campaign_id:
        query = select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.status == CampaignStatus.active,
        )
        if user_id_filter is not None:
            query = query.where(Campaign.user_id == user_id_filter)

        result = await db.execute(query)
        campaign = result.scalar_one_or_none()
        if not campaign:
            return PendingTasksResponse(tasks=[], campaign_id=None, chunk_id=None, pause_minutes=0)

        today = datetime.now(timezone.utc).date()
        if _reset_daily_if_needed(campaign, today):
            await db.commit()

        if campaign.sent_today >= campaign.daily_limit:
            return PendingTasksResponse(
                tasks=[], campaign_id=campaign_id, chunk_id=None, pause_minutes=0
            )

        tasks, pause_minutes = await get_next_chunk(db, campaign_id)
    else:
        query = select(Campaign).where(Campaign.status == CampaignStatus.active)
        if user_id_filter is not None:
            query = query.where(Campaign.user_id == user_id_filter)

        result = await db.execute(query)
        campaigns = result.scalars().all()

        tasks = []
        pause_minutes = 30
        campaign_id = None

        today = datetime.now(timezone.utc).date()
        dirty = False
        for campaign in campaigns:
            if _reset_daily_if_needed(campaign, today):
                dirty = True
            if campaign.sent_today >= campaign.daily_limit:
                continue
            chunk, pause_minutes = await get_next_chunk(db, campaign.id)
            if chunk:
                tasks = chunk
                campaign_id = campaign.id
                break

        if dirty:
            await db.commit()

    if not tasks:
        return PendingTasksResponse(
            tasks=[], campaign_id=campaign_id, chunk_id=None, pause_minutes=0
        )

    # Fetch all leads for this chunk in a single query
    lead_ids = [t.lead_id for t in tasks if t.lead_id]
    leads_by_id: dict[int, Lead] = {}
    if lead_ids:
        leads_result = await db.execute(select(Lead).where(Lead.id.in_(lead_ids)))
        leads_by_id = {lead.id: lead for lead in leads_result.scalars().all()}

    task_responses = []
    for task in tasks:
        payload = dict(task.payload or {})
        lead = leads_by_id.get(task.lead_id)
        if lead:
            payload.update(
                {
                    "profile_url": lead.profile_url,
                    "name": lead.name,
                    "headline": lead.headline,
                    "connection_message": lead.connection_message,
                }
            )
        task_responses.append(
            TaskResponse(
                id=task.id,
                campaign_id=task.campaign_id,
                lead_id=task.lead_id,
                type=task.type,
                status=task.status,
                chunk_id=task.chunk_id,
                payload=payload,
                created_at=task.created_at,
            )
        )

    chunk_id = tasks[0].chunk_id if tasks else None
    return PendingTasksResponse(
        tasks=task_responses,
        campaign_id=campaign_id,
        chunk_id=chunk_id,
        pause_minutes=pause_minutes,
    )


@router.post("/{task_id}/update", response_model=TaskResponse)
async def update_task(
    task_id: int,
    data: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(verify_agent_key_only),
):
    task = await mark_task_complete(db, task_id, data.status, data.error_message)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    await log_action(
        db,
        task.campaign_id,
        f"task_{data.status.value}",
        {"task_id": task_id, "error": data.error_message},
    )

    return TaskResponse(
        id=task.id,
        campaign_id=task.campaign_id,
        lead_id=task.lead_id,
        type=task.type,
        status=task.status,
        chunk_id=task.chunk_id,
        payload=task.payload or {},
        created_at=task.created_at,
    )


@router.get("/campaign/{campaign_id}/stats", response_model=dict)
async def get_campaign_stats(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from sqlalchemy import func

    result = await db.execute(
        select(Task.status, func.count(Task.id))
        .where(Task.campaign_id == campaign_id)
        .group_by(Task.status)
    )
    stats = {row[0].value: row[1] for row in result.all()}

    campaign_result = await db.execute(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.user_id == str(current_user.id),
        )
    )
    campaign = campaign_result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    logs_result = await db.execute(
        select(ExecutionLog)
        .where(ExecutionLog.campaign_id == campaign_id)
        .order_by(ExecutionLog.timestamp.desc())
        .limit(20)
    )
    logs = logs_result.scalars().all()

    return {
        "task_stats": stats,
        "sent_today": campaign.sent_today if campaign else 0,
        "daily_limit": campaign.daily_limit if campaign else 0,
        "recent_logs": [
            {"action": l.action_type, "timestamp": str(l.timestamp), "details": l.details}
            for l in logs
        ],
    }

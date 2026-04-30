import random
from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..models.campaign import Campaign, CampaignStatus
from ..models.lead import Lead, LeadStatus
from ..models.task import Task, TaskStatus, TaskType
from ..models.execution_log import ExecutionLog


def _reset_daily_if_needed(campaign, today) -> bool:
    if campaign.last_reset_date != today:
        campaign.sent_today = 0
        campaign.last_reset_date = today
        return True
    return False


async def create_tasks_for_approved_leads(
    db: AsyncSession,
    campaign_id: int,
    lead_ids: list[int],
) -> list[Task]:
    chunk_size = random.randint(settings.CHUNK_SIZE_MIN, settings.CHUNK_SIZE_MAX)
    tasks = []
    chunk_id = 0

    for i in range(0, len(lead_ids), chunk_size):
        chunk = lead_ids[i : i + chunk_size]
        for lead_id in chunk:
            task = Task(
                campaign_id=campaign_id,
                lead_id=lead_id,
                type=TaskType.send_connection,
                status=TaskStatus.pending,
                chunk_id=chunk_id,
                payload={"chunk_size": len(chunk)},
            )
            db.add(task)
            tasks.append(task)
        chunk_id += 1

    await db.commit()
    return tasks


async def get_next_chunk(
    db: AsyncSession, campaign_id: int
) -> tuple[list[Task], int]:
    scrape_result = await db.execute(
        select(Task)
        .where(
            Task.campaign_id == campaign_id,
            Task.status == TaskStatus.pending,
            Task.type == TaskType.scrape_leads,
        )
        .order_by(Task.id)
        .limit(1)
    )
    scrape_task = scrape_result.scalar_one_or_none()
    if scrape_task:
        return [scrape_task], 2

    pause_minutes = random.randint(settings.PAUSE_MIN_MINUTES, settings.PAUSE_MAX_MINUTES)

    # Subquery finds the lowest pending chunk_id in one round-trip.
    # When no tasks exist, func.min returns NULL and the WHERE clause matches nothing.
    min_chunk_subq = (
        select(func.min(Task.chunk_id))
        .where(
            Task.campaign_id == campaign_id,
            Task.status == TaskStatus.pending,
            Task.type == TaskType.send_connection,
        )
        .scalar_subquery()
    )
    result = await db.execute(
        select(Task)
        .where(
            Task.campaign_id == campaign_id,
            Task.status == TaskStatus.pending,
            Task.type == TaskType.send_connection,
            Task.chunk_id == min_chunk_subq,
        )
        .order_by(Task.id)
    )
    return list(result.scalars().all()), pause_minutes


async def mark_task_complete(
    db: AsyncSession,
    task_id: int,
    status: TaskStatus,
    error_message: str | None = None,
) -> Task | None:
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        return None

    now = datetime.now(timezone.utc)
    task.status = status
    task.error_message = error_message
    task.updated_at = now

    lead = None
    if task.lead_id:
        lead_result = await db.execute(select(Lead).where(Lead.id == task.lead_id))
        lead = lead_result.scalar_one_or_none()

    if status == TaskStatus.completed and lead:
        lead.status = LeadStatus.sent
        lead.sent_at = now

        campaign_result = await db.execute(
            select(Campaign).where(Campaign.id == task.campaign_id)
        )
        campaign = campaign_result.scalar_one_or_none()
        if campaign:
            _reset_daily_if_needed(campaign, now.date())
            campaign.sent_today = (campaign.sent_today or 0) + 1

    elif status == TaskStatus.failed and lead:
        lead.status = LeadStatus.failed

    await db.commit()
    await db.refresh(task)
    return task


async def log_action(
    db: AsyncSession,
    campaign_id: int,
    action_type: str,
    details: dict,
) -> None:
    log = ExecutionLog(
        campaign_id=campaign_id,
        action_type=action_type,
        details=details,
    )
    db.add(log)
    await db.commit()

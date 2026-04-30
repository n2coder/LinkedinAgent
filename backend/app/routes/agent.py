from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.campaign import Campaign
from ..models.execution_log import ExecutionLog
from ..models.user import User
from ..schemas.task import HeartbeatRequest
from ..services.task_service import log_action
from ..services.agent_auth import verify_agent_key_only
from ..services.auth_service import get_current_user

router = APIRouter(prefix="/agent", tags=["agent"])

_ONLINE_THRESHOLD_MINUTES = 5


@router.post("/heartbeat")
async def heartbeat(
    data: HeartbeatRequest,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(verify_agent_key_only),
):
    """Local agent pings this to report it's alive and update execution state."""
    if data.campaign_id:
        await log_action(
            db,
            data.campaign_id,
            "heartbeat",
            {
                "current_chunk": data.current_chunk,
                "tasks_completed_today": data.tasks_completed_today,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )

    return {
        "status": "ok",
        "server_time": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/status")
async def agent_status():
    return {
        "agent_endpoint": "ok",
        "server_time": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/campaign-status")
async def campaign_agent_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns the agent online/offline status for each of the user's campaigns,
    derived from the most recent heartbeat log entry.
    Online = heartbeat received within the last 5 minutes.
    """
    campaigns_result = await db.execute(
        select(Campaign.id).where(Campaign.user_id == str(current_user.id))
    )
    campaign_ids = [row[0] for row in campaigns_result.all()]

    if not campaign_ids:
        return {"campaigns": []}

    # Subquery: most recent heartbeat timestamp per campaign
    latest_hb = await db.execute(
        select(
            ExecutionLog.campaign_id,
            func.max(ExecutionLog.timestamp).label("last_seen"),
        )
        .where(
            ExecutionLog.campaign_id.in_(campaign_ids),
            ExecutionLog.action_type == "heartbeat",
        )
        .group_by(ExecutionLog.campaign_id)
    )

    now = datetime.now(timezone.utc)
    threshold = now - timedelta(minutes=_ONLINE_THRESHOLD_MINUTES)
    hb_map = {row.campaign_id: row.last_seen for row in latest_hb.all()}

    statuses = []
    for cid in campaign_ids:
        last_seen = hb_map.get(cid)
        if last_seen is None:
            status = "never"
            minutes_ago = None
        else:
            # Ensure timezone-aware for comparison
            if last_seen.tzinfo is None:
                last_seen = last_seen.replace(tzinfo=timezone.utc)
            minutes_ago = round((now - last_seen).total_seconds() / 60, 1)
            status = "online" if last_seen >= threshold else "offline"

        statuses.append({
            "campaign_id": cid,
            "status": status,
            "last_seen": last_seen.isoformat() if last_seen else None,
            "minutes_ago": minutes_ago,
        })

    return {"campaigns": statuses}

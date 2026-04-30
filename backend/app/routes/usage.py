"""
OpenAI usage tracking and cost control routes.
- GET  /api/usage/stats — current user's daily AI usage stats
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.user import User
from ..services.auth_service import get_current_user
from ..services.usage_tracker import get_daily_usage_stats

router = APIRouter(prefix="/usage", tags=["usage"])


@router.get("/stats")
async def usage_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get today's OpenAI usage statistics for the authenticated user."""
    stats = await get_daily_usage_stats(db, current_user.id)
    return stats

"""
OpenAI usage tracking and cost control service.
Tracks token usage per user per day and enforces daily budget limits.
"""
from datetime import date

from openai import OpenAI
from sqlalchemy import select, func as sa_func
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..models.ai_usage import AIActionType, AIUsage

client = OpenAI(api_key=settings.OPENAI_API_KEY)


async def check_daily_budget(db: AsyncSession, user_id: int) -> bool:
    """
    Check if the user has remaining daily budget for OpenAI calls.
    Returns True if under budget, False if exceeded.
    """
    today = date.today()
    result = await db.execute(
        select(sa_func.coalesce(sa_func.sum(AIUsage.cost_estimate), 0.0))
        .where(
            AIUsage.user_id == user_id,
            AIUsage.usage_date == today,
        )
    )
    total_spent = result.scalar()
    remaining = settings.OPENAI_DAILY_BUDGET - total_spent
    return remaining > 0.0


async def get_daily_usage_stats(db: AsyncSession, user_id: int) -> dict:
    """Get today's OpenAI usage stats for a user."""
    today = date.today()
    result = await db.execute(
        select(
            AIUsage.action_type,
            sa_func.count(AIUsage.id),
            sa_func.coalesce(sa_func.sum(AIUsage.cost_estimate), 0.0),
        )
        .where(
            AIUsage.user_id == user_id,
            AIUsage.usage_date == today,
        )
        .group_by(AIUsage.action_type)
    )
    rows = result.all()

    total_cost = 0.0
    total_calls = 0
    breakdown = {}
    for action_type, count, cost in rows:
        breakdown[action_type.value] = {"calls": count, "cost": round(cost, 6)}
        total_cost += cost
        total_calls += count

    return {
        "total_calls": total_calls,
        "total_cost": round(total_cost, 6),
        "daily_budget": settings.OPENAI_DAILY_BUDGET,
        "remaining_budget": round(settings.OPENAI_DAILY_BUDGET - total_cost, 6),
        "breakdown": breakdown,
    }


def estimate_cost(prompt_tokens: int, completion_tokens: int) -> float:
    """Estimate cost in USD for a GPT-4o-mini API call."""
    prompt_cost = (prompt_tokens / 1000) * settings.OPENAI_COST_PER_1K_PROMPT
    completion_cost = (completion_tokens / 1000) * settings.OPENAI_COST_PER_1K_COMPLETION
    return round(prompt_cost + completion_cost, 8)


async def track_usage(
    db: AsyncSession,
    user_id: int,
    action_type: AIActionType,
    prompt_tokens: int,
    completion_tokens: int,
    model: str = "gpt-4o-mini",
) -> AIUsage:
    """Record an AI API usage entry."""
    cost = estimate_cost(prompt_tokens, completion_tokens)
    today = date.today()

    usage = AIUsage(
        user_id=user_id,
        action_type=action_type,
        tokens_prompt=prompt_tokens,
        tokens_completion=completion_tokens,
        model=model,
        cost_estimate=cost,
        usage_date=today,
    )
    db.add(usage)
    await db.commit()
    return usage


class BudgetExceededError(Exception):
    """Raised when the daily OpenAI budget has been exceeded."""
    pass

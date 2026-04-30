"""
Dual authentication for agent-facing endpoints.
Can authenticate via either:
1. X-Agent-Key header (for local agent machine-to-machine calls)
2. Bearer JWT (for browser UI calls)
"""
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import get_db
from ..models.user import User
from .auth_service import decode_access_token


async def verify_agent_or_user(
    authorization: str | None = Header(None),
    x_agent_key: str | None = Header(None),
    db: AsyncSession = Depends(get_db),
) -> User | dict:
    """
    Accepts either:
    - X-Agent-Key header (local agent) → returns {"mode": "agent"}
    - Authorization: Bearer <token> (browser user) → returns User
    """
    # Try agent key first
    if x_agent_key:
        if x_agent_key == settings.AGENT_API_KEY:
            return {"mode": "agent"}
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid agent key",
        )

    # Try JWT
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1]
        payload = decode_access_token(token)
        user_id_str = payload.get("sub")
        if user_id_str:
            from sqlalchemy import select
            try:
                user_id = int(user_id_str)
                result = await db.execute(select(User).where(User.id == user_id))
                user = result.scalar_one_or_none()
                if user and user.is_active:
                    return user
            except (ValueError, Exception):
                pass

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required. Provide X-Agent-Key or Bearer token.",
    )


async def verify_agent_key_only(
    x_agent_key: str = Header(...),
) -> dict:
    """Strict agent-only auth for local agent endpoints."""
    if x_agent_key != settings.AGENT_API_KEY:
        raise HTTPException(status_code=403, detail="Invalid agent key")
    return {"mode": "agent"}

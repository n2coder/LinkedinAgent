"""Pulls pending task chunks from the cloud backend."""
import asyncio
import logging

import httpx

from ..config import settings

logger = logging.getLogger(__name__)

_MAX_RETRIES = 3
_BACKOFF = [1, 2, 4]  # seconds between attempts


class TaskPuller:
    def __init__(self):
        self._headers = {
            "X-Agent-Key": settings.AGENT_API_KEY,
            "Content-Type": "application/json",
        }

    async def _request(self, method: str, url: str, *, timeout: int = 30, **kwargs) -> dict:
        """HTTP request with exponential backoff on transient failures."""
        for attempt in range(_MAX_RETRIES):
            try:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    resp = await client.request(method, url, headers=self._headers, **kwargs)
                    if resp.status_code >= 500 and attempt < _MAX_RETRIES - 1:
                        raise httpx.HTTPStatusError(
                            f"Server error {resp.status_code}",
                            request=resp.request,
                            response=resp,
                        )
                    resp.raise_for_status()
                    return resp.json()
            except (httpx.ConnectError, httpx.TimeoutException, httpx.RemoteProtocolError, httpx.HTTPStatusError) as exc:
                is_retryable = not isinstance(exc, httpx.HTTPStatusError) or exc.response.status_code >= 500
                if not is_retryable or attempt == _MAX_RETRIES - 1:
                    raise
                delay = _BACKOFF[attempt]
                logger.warning("[task_puller] %s %s failed (attempt %d/%d): %s — retrying in %ds",
                               method, url, attempt + 1, _MAX_RETRIES, exc, delay)
                await asyncio.sleep(delay)
        raise RuntimeError("unreachable")

    async def get_pending_chunk(self, campaign_id: int | None = None) -> dict:
        """Fetch the next chunk of tasks from the backend."""
        params = {}
        if campaign_id:
            params["campaign_id"] = campaign_id
        return await self._request("GET", f"{settings.BACKEND_URL}/api/tasks/pending", params=params)

    async def update_task(self, task_id: int, status: str, error: str | None = None) -> dict:
        """Report task completion back to the backend."""
        payload = {"status": status}
        if error:
            payload["error_message"] = error
        return await self._request("POST", f"{settings.BACKEND_URL}/api/tasks/{task_id}/update", json=payload)

    async def heartbeat(
        self,
        campaign_id: int | None = None,
        current_chunk: int | None = None,
        tasks_completed_today: int | None = None,
    ) -> dict:
        return await self._request(
            "POST",
            f"{settings.BACKEND_URL}/api/agent/heartbeat",
            timeout=10,
            json={
                "campaign_id": campaign_id,
                "current_chunk": current_chunk,
                "tasks_completed_today": tasks_completed_today,
            },
        )

    async def save_scraped_leads(self, campaign_id: int, leads: list[dict]) -> dict:
        """Post scraped profiles to the backend — it auto-generates messages."""
        return await self._request(
            "POST",
            f"{settings.BACKEND_URL}/api/campaigns/{campaign_id}/save-scraped-leads",
            timeout=60,
            json={"leads": leads},
        )

    async def check_campaign_status(self, campaign_id: int) -> str | None:
        """Returns campaign status string or None if unreachable."""
        try:
            data = await self._request("GET", f"{settings.BACKEND_URL}/api/campaigns/{campaign_id}", timeout=10)
            return data.get("status")
        except Exception:
            return None

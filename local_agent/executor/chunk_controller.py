import asyncio
from datetime import datetime

from playwright.async_api import Page

from ..automation.linkedin_actions import send_connection_request
from ..automation.linkedin_scraper import scrape_search_results
from ..executor.behavior_engine import (
    inter_chunk_pause,
    maybe_view_profile,
    random_action_delay,
    should_close_browser,
    simulate_idle,
    simulate_scroll,
)
from ..executor.task_puller import TaskPuller


class ChunkController:
    def __init__(self, task_puller: TaskPuller):
        self._puller = task_puller
        self._completed_today = 0
        self._running = True

    def stop(self) -> None:
        self._running = False

    async def _safe_heartbeat(self, campaign_id: int | None, chunk_id: int | None) -> None:
        try:
            await self._puller.heartbeat(
                campaign_id=campaign_id,
                current_chunk=chunk_id,
                tasks_completed_today=self._completed_today,
            )
        except Exception:
            pass

    async def execute_scrape_task(self, page: Page, task: dict) -> bool:
        payload = task.get("payload", {})
        search_url = payload.get("search_url")
        max_leads = payload.get("max_leads", 25)
        campaign_id = task.get("campaign_id")
        task_id = task.get("id")

        if not search_url:
            await self._puller.update_task(task_id, "failed", "No search_url in task payload")
            return False

        print(f"\n[scrape] Starting lead scrape for campaign {campaign_id}")
        print(f"[scrape] Target: {max_leads} leads")

        await self._safe_heartbeat(campaign_id, 0)

        try:
            leads = await scrape_search_results(page, search_url, max_leads)
            if not leads:
                await self._puller.update_task(task_id, "failed", "No leads found on search page")
                return False

            result = await self._puller.save_scraped_leads(campaign_id, leads)
            saved = result.get("saved", 0)
            print(f"[scrape] Saved {saved} leads — AI messages generated automatically")
            print(f"[scrape] Go to the dashboard to review and approve the batch")

            await self._puller.update_task(task_id, "completed")
            return True

        except Exception as e:
            print(f"[scrape] Error: {e}")
            await self._puller.update_task(task_id, "failed", str(e))
            return False

    async def execute_chunk(self, page: Page, chunk_data: dict) -> dict:
        tasks = chunk_data.get("tasks", [])
        campaign_id = chunk_data.get("campaign_id")
        chunk_id = chunk_data.get("chunk_id")
        pause_minutes = chunk_data.get("pause_minutes", 30)

        if not tasks:
            return {"executed": 0, "pause_minutes": 0}

        print(f"\n[chunk] Starting chunk {chunk_id} — {len(tasks)} tasks")
        print(f"[chunk] Campaign: {campaign_id}")
        print(f"[chunk] Time: {datetime.now().strftime('%H:%M:%S')}\n")

        executed = 0

        for i, task in enumerate(tasks):
            if not self._running:
                print("[chunk] Stop signal received — halting execution")
                break

            lead = task.get("payload", {})
            profile_url = lead.get("profile_url")
            message = lead.get("connection_message")
            name = lead.get("name", "Unknown")

            if not profile_url:
                await self._puller.update_task(task["id"], "skipped", "No profile URL")
                continue

            print(f"  [{i+1}/{len(tasks)}] Processing: {name}")
            print(f"  URL: {profile_url}")

            await simulate_idle(page, f"before connecting to {name}")
            await maybe_view_profile(page, profile_url)

            success, error = await send_connection_request(page, profile_url, message)

            if success:
                await self._puller.update_task(task["id"], "completed")
                self._completed_today += 1
                executed += 1
                print(f"  [chunk] SUCCESS: {name}")
            else:
                await self._puller.update_task(task["id"], "failed", error)
                print(f"  [chunk] FAILED: {name} — {error}")

            await self._safe_heartbeat(campaign_id, chunk_id)

            if i < len(tasks) - 1:
                await random_action_delay()

        print(f"\n[chunk] Chunk {chunk_id} complete — {executed}/{len(tasks)} sent")
        return {"executed": executed, "pause_minutes": pause_minutes}

    async def run_campaign(self, page: Page, campaign_id: int | None = None) -> None:
        print("\n[controller] Starting campaign execution loop")
        consecutive_empty = 0

        while self._running:
            try:
                chunk_data = await self._puller.get_pending_chunk(campaign_id)
            except Exception as e:
                print(f"[controller] Failed to fetch tasks: {e}")
                await asyncio.sleep(60)
                continue

            tasks = chunk_data.get("tasks", [])
            if not tasks:
                consecutive_empty += 1
                if consecutive_empty >= 3:
                    print("[controller] No more pending tasks — campaign complete")
                    break
                print(f"[controller] No tasks available — waiting 5 min (attempt {consecutive_empty}/3)")
                await asyncio.sleep(300)
                continue

            consecutive_empty = 0

            if campaign_id:
                status = await self._puller.check_campaign_status(campaign_id)
                if status in ("paused", "completed"):
                    print(f"[controller] Campaign {status} — stopping")
                    break

            first_task = tasks[0] if tasks else {}
            task_type = first_task.get("type", "send_connection")

            if task_type == "scrape_leads":
                await self.execute_scrape_task(page, first_task)
                pause_minutes = 2
            else:
                result = await self.execute_chunk(page, chunk_data)
                pause_minutes = result.get("pause_minutes", 30)

            if not self._running:
                break

            close_browser = await should_close_browser()
            if close_browser:
                print("[controller] Closing browser between chunks")
                return

            if pause_minutes > 0:
                await inter_chunk_pause(pause_minutes)

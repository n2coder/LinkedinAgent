"""
Local agent entry point.
Run this on your machine to start executing LinkedIn outreach campaigns.

Usage:
    python -m executor.main
    python -m executor.main --campaign-id 1
    python -m executor.main --resume
"""
import argparse
import asyncio
import signal
import sys

from ..automation.browser_manager import BrowserManager
from ..executor.chunk_controller import ChunkController
from ..executor.session_manager import SessionManager
from ..executor.task_puller import TaskPuller


class Agent:
    def __init__(self, campaign_id: int | None = None):
        self.campaign_id = campaign_id
        self._browser = BrowserManager()
        self._puller = TaskPuller()
        self._session = SessionManager(self._browser)
        self._controller = ChunkController(self._puller)
        self._stop_event = asyncio.Event()

    def _handle_signal(self, *_) -> None:
        print("\n[agent] Interrupt received — stopping after current task...")
        self._controller.stop()
        self._stop_event.set()

    async def run(self) -> None:
        # add_signal_handler is not supported on Windows — use KeyboardInterrupt instead
        if sys.platform != "win32":
            loop = asyncio.get_event_loop()
            loop.add_signal_handler(signal.SIGINT, self._handle_signal)
            loop.add_signal_handler(signal.SIGTERM, self._handle_signal)

        print("=" * 60)
        print("  LinkedIn Outreach Agent")
        print("  Human-Simulated Execution Engine")
        print("=" * 60)

        if self.campaign_id:
            print(f"[agent] Campaign ID: {self.campaign_id}")
        else:
            print("[agent] Running all active campaigns")

        try:
            await self._run_with_browser_restarts()
        finally:
            await self._session.close()
            print("[agent] Agent stopped.")

    async def _run_with_browser_restarts(self) -> None:
        """Run the campaign loop, restarting the browser when needed."""
        while not self._stop_event.is_set():
            try:
                page = await self._session.ensure_logged_in()
                await self._controller.run_campaign(page, self.campaign_id)

                if self._stop_event.is_set():
                    break

                # Controller returned (browser close requested) — restart
                print("[agent] Restarting browser...")
                await self._browser.close()
                await asyncio.sleep(5)

            except Exception as e:
                print(f"[agent] Error: {e}")
                try:
                    await self._browser.close()
                except Exception:
                    pass
                if not self._stop_event.is_set():
                    print("[agent] Recovering in 60 seconds...")
                    await asyncio.sleep(60)
                else:
                    break


def main():
    parser = argparse.ArgumentParser(description="LinkedIn Outreach Agent")
    parser.add_argument("--campaign-id", type=int, help="Specific campaign ID to run")
    parser.add_argument("--resume", action="store_true", help="Resume from last state")
    args = parser.parse_args()

    agent = Agent(campaign_id=args.campaign_id)

    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

    try:
        asyncio.run(agent.run())
    except KeyboardInterrupt:
        print("\n[agent] Stopped by user.")


if __name__ == "__main__":
    main()

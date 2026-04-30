"""
Human behavior simulation engine.
All timing values are randomized to avoid pattern detection.
"""
import asyncio
import random

from playwright.async_api import Page

from ..config import settings


async def simulate_idle(page: Page, label: str = "thinking") -> None:
    """Pause like a human reading the page."""
    duration = random.uniform(settings.IDLE_MIN, settings.IDLE_MAX)
    print(f"  [behavior] idle ({label}): {duration:.1f}s")
    await asyncio.sleep(duration)


async def simulate_scroll(page: Page) -> None:
    """Scroll the page in a human-like pattern — not smooth, not uniform."""
    scroll_count = random.randint(2, 5)
    for _ in range(scroll_count):
        try:
            direction = random.choice([1, 1, 1, -1])  # mostly down
            pixels = random.randint(150, 500) * direction
            await page.evaluate(f"window.scrollBy(0, {pixels})")
            await asyncio.sleep(random.uniform(
                settings.SCROLL_DELAY_MIN, settings.SCROLL_DELAY_MAX
            ))
        except Exception:
            # Page navigated mid-scroll — stop gracefully
            break


async def simulate_hesitation(page: Page) -> None:
    """Pause right before clicking — mimics decision making."""
    duration = random.uniform(settings.HESITATION_MIN, settings.HESITATION_MAX)
    print(f"  [behavior] hesitation: {duration:.1f}s")
    await asyncio.sleep(duration)


async def simulate_mouse_drift(page: Page) -> None:
    """Move mouse to a random area of the page before acting."""
    viewport = page.viewport_size
    if not viewport:
        return
    x = random.randint(100, viewport["width"] - 100)
    y = random.randint(100, viewport["height"] - 200)
    await page.mouse.move(x, y)
    await asyncio.sleep(random.uniform(0.3, 0.8))


async def maybe_view_profile(page: Page, profile_url: str) -> bool:
    """50% chance to briefly view a profile before sending a request."""
    if random.random() < 0.5:
        return False

    print(f"  [behavior] viewing profile briefly: {profile_url}")
    try:
        await page.goto(profile_url, wait_until="domcontentloaded", timeout=15000)
        await simulate_scroll(page)
        await simulate_idle(page, "reading profile")
        return True
    except Exception as e:
        print(f"  [behavior] profile view failed: {e}")
        return False


async def random_action_delay() -> None:
    """Pause between individual actions within a chunk."""
    duration = random.uniform(settings.ACTION_DELAY_MIN, settings.ACTION_DELAY_MAX)
    print(f"  [behavior] inter-action pause: {duration:.0f}s")
    await asyncio.sleep(duration)


async def inter_chunk_pause(pause_minutes: int) -> None:
    """Long pause between chunks — the key to avoiding detection."""
    seconds = pause_minutes * 60
    print(f"\n[behavior] CHUNK COMPLETE — pausing {pause_minutes} min ({seconds}s)\n")
    await asyncio.sleep(seconds)


async def should_close_browser() -> bool:
    """Randomly decide whether to close and reopen the browser between chunks."""
    return random.random() < 0.4  # 40% chance

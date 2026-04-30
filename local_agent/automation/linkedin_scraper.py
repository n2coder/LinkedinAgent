"""
LinkedIn search result scraper.
Opens the campaign search URL, scrolls through pages, extracts profiles automatically.
"""
import asyncio
import random
import re

from playwright.async_api import Page, TimeoutError as PlaywrightTimeout

from ..executor.behavior_engine import simulate_scroll


def _clean_profile_url(href: str) -> str | None:
    """Extract clean /in/username URL, strip query params and tracking."""
    if not href or "/in/" not in href:
        return None
    match = re.search(r"(https?://[a-z.]*linkedin\.com/in/[^/?#]+)", href)
    if match:
        return match.group(1)
    match = re.search(r"(/in/[^/?#]+)", href)
    if match:
        return "https://www.linkedin.com" + match.group(1)
    return None


async def _extract_leads_from_page(page: Page) -> list[dict]:
    """
    Extract leads using JavaScript with minimal dependence on LinkedIn class names.
    """
    try:
        await page.wait_for_selector("a[href*='/in/']", timeout=10000)
    except PlaywrightTimeout:
        print("  [scraper] No profile links found on page")
        return []

    leads_raw = await page.evaluate("""
        () => {
            const results = [];
            const seenUrls = new Set();

            const cleanText = text => (text || '').replace(/\\s+/g, ' ').trim();
            const isDegree = text => /^[•·\\s]*(1st|2nd|3rd\\+?|LION)[\\s•·]*$/i.test(text);
            const isMutual = text => /mutual connection/i.test(text);
            const isNoise = text => /^(Connect|Follow|Message|Pending|View|Invite|Save|More|Remove|Open to work|Hiring|Promoted|Premium|LinkedIn Member|Show all|See all|Try Premium|Visited|Viewed)$/i.test(text);
            const cleanName = text => cleanText(text).replace(/[•·]\\s*(1st|2nd|3rd\\+?|LION)/gi, '').trim();

            const looksLikeName = text => {
                const value = cleanName(text);
                if (!value) return false;
                if (value.length < 3 || value.length > 80) return false;
                if (value.split(' ').length > 6) return false;
                if (/linkedin member/i.test(value)) return false;
                if (isMutual(value) || isNoise(value)) return false;
                if (/[,|@]/.test(value)) return false;
                return /[A-Za-z]/.test(value);
            };

            const getProfileUrl = link => {
                const href = link?.href || '';
                const match = href.match(/linkedin\\.com\\/in\\/([^/?#&]+)/i);
                return match ? `https://www.linkedin.com/in/${match[1]}` : null;
            };

            const collectTextLines = card => {
                const lines = [];
                const seen = new Set();
                card.querySelectorAll('span, div, p, a').forEach(el => {
                    if (!el || el.children.length > 0) return;
                    const text = cleanText(el.innerText || el.textContent || '');
                    if (!text || text.length < 2) return;
                    if (seen.has(text)) return;
                    seen.add(text);
                    lines.push(text);
                });
                return lines;
            };

            const findLocation = textLines => (
                textLines.find(text =>
                    text.length >= 5 &&
                    text.length <= 80 &&
                    (
                        text.includes(',') ||
                        /\\b(India|United States|USA|Canada|United Kingdom|UK|Australia|Germany|France|Singapore)\\b/i.test(text)
                    ) &&
                    !/^Past:/i.test(text) &&
                    !/^Summary:/i.test(text) &&
                    !/^Current:/i.test(text)
                ) || ''
            );

            const findHeadline = (textLines, name, location) => (
                textLines.find(text =>
                    text !== name &&
                    text !== location &&
                    text.length >= 8 &&
                    text.length <= 140 &&
                    !isDegree(text) &&
                    !isMutual(text) &&
                    !isNoise(text) &&
                    !/^Past:/i.test(text) &&
                    !/^Summary:/i.test(text) &&
                    !/^Current:/i.test(text) &&
                    !/^\\d/.test(text)
                ) || ''
            );

            const findName = (card, profileLink, textLines) => {
                const candidates = [];
                const push = value => {
                    const text = cleanName(value);
                    if (looksLikeName(text)) candidates.push(text);
                };

                card.querySelectorAll('[aria-label]').forEach(el => {
                    const label = el.getAttribute('aria-label') || '';
                    let match = label.match(/View (.+?)'?s profile/i);
                    if (match) push(match[1]);
                    match = label.match(/Invite (.+?) to connect/i);
                    if (match) push(match[1]);
                    match = label.match(/(?:Connect|Follow|Message) with (.+)/i);
                    if (match) push(match[1]);
                    match = label.match(/^(.+?)'?s profile picture/i);
                    if (match) push(match[1]);
                });

                const image = card.querySelector('img[alt]');
                if (image) push(image.getAttribute('alt'));

                const anonymizedName = card.querySelector('[data-anonymize="person-name"]');
                if (anonymizedName) {
                    push(anonymizedName.innerText || anonymizedName.textContent || '');
                }

                if (profileLink) {
                    push(profileLink.innerText || profileLink.textContent || '');
                    const innerSpan = profileLink.querySelector('span[aria-hidden="true"], span');
                    if (innerSpan) {
                        push(innerSpan.innerText || innerSpan.textContent || '');
                    }
                }

                textLines.slice(0, 5).forEach(push);
                return candidates[0] || '';
            };

            const cards = Array.from(document.querySelectorAll('li, div, section, article')).filter(card => {
                if (!card || !card.querySelector) return false;
                const links = card.querySelectorAll('a[href*="/in/"]');
                if (links.length !== 1) return false;
                return cleanText(card.innerText || '').length >= 20;
            });

            for (const card of cards) {
                const profileLink = card.querySelector('a[href*="/in/"]');
                const profileUrl = getProfileUrl(profileLink);
                if (!profileUrl || seenUrls.has(profileUrl)) continue;

                const textLines = collectTextLines(card);
                const location = findLocation(textLines);
                const name = findName(card, profileLink, textLines);
                const headline = findHeadline(textLines, name, location);

                if (!name) continue;

                seenUrls.add(profileUrl);
                results.push({ profileUrl, name, headline, location });
            }

            return results;
        }
    """)

    leads = []
    for item in leads_raw or []:
        profile_url = item.get("profileUrl", "")
        if not profile_url:
            continue
        leads.append(
            {
                "profile_url": profile_url,
                "name": item.get("name", ""),
                "headline": item.get("headline", ""),
                "location": item.get("location", ""),
            }
        )

    if not leads:
        link_count = await page.evaluate(
            "() => document.querySelectorAll('a[href*=\"/in/\"]').length"
        )
        print(
            f"  [scraper] Debug - /in/ links on page: {link_count}, cards parsed: {len(leads_raw or [])}"
        )

    return leads


async def scrape_search_results(
    page: Page,
    search_url: str,
    max_leads: int = 25,
) -> list[dict]:
    """
    Open the LinkedIn search URL and scrape up to max_leads profiles.
    Handles pagination automatically.
    """
    print(f"\n[scraper] Starting scrape - target: {max_leads} leads")
    print(f"[scraper] URL: {search_url}")

    all_leads: list[dict] = []
    seen_urls: set[str] = set()
    page_num = 1

    try:
        await page.goto(search_url, wait_until="domcontentloaded", timeout=20000)
        try:
            await page.wait_for_load_state("networkidle", timeout=8000)
        except Exception:
            pass
        await asyncio.sleep(random.uniform(2, 4))
    except PlaywrightTimeout:
        print("[scraper] Timeout loading search URL")
        return []

    if "linkedin.com/login" in page.url or "uas/login" in page.url:
        print("[scraper] LinkedIn session expired - please log in again")
        from ..automation.linkedin_actions import manual_login

        await manual_login(page)
        await page.goto(search_url, wait_until="domcontentloaded", timeout=20000)
        await asyncio.sleep(random.uniform(2, 4))

    while len(all_leads) < max_leads:
        print(f"  [scraper] Page {page_num} - collected so far: {len(all_leads)}")

        await asyncio.sleep(random.uniform(2, 4))

        current_url = page.url
        if "login" in current_url or "authwall" in current_url:
            print("[scraper] Redirected to login - stopping")
            break

        await simulate_scroll(page)
        await asyncio.sleep(random.uniform(1.5, 3))

        try:
            await page.evaluate("1 + 1")
        except Exception:
            print("[scraper] Page context lost - stopping scrape")
            break

        page_leads = await _extract_leads_from_page(page)

        new_leads = []
        for lead in page_leads:
            if lead["profile_url"] not in seen_urls:
                seen_urls.add(lead["profile_url"])
                new_leads.append(lead)

        all_leads.extend(new_leads)
        print(f"  [scraper] Found {len(new_leads)} new leads on page {page_num}")

        if len(all_leads) >= max_leads:
            break

        next_btn = None
        for sel in [
            "button[aria-label='Next']",
            "button[aria-label*='Next']",
            "button.artdeco-pagination__button--next",
            "button.artdeco-pagination__button--next:not([disabled])",
            "button[aria-label='Next']:not([disabled])",
            "[data-test-pagination-page-btn]:last-child",
        ]:
            try:
                btn = await page.query_selector(sel)
                if btn:
                    disabled = await btn.get_attribute("disabled")
                    aria_disabled = await btn.get_attribute("aria-disabled")
                    if not disabled and aria_disabled != "true":
                        next_btn = btn
                        break
            except Exception:
                continue

        if not next_btn:
            print(f"  [scraper] No next page - stopping at {len(all_leads)} leads")
            break

        await asyncio.sleep(random.uniform(1.5, 3))
        await next_btn.click()
        await asyncio.sleep(random.uniform(2, 4))
        page_num += 1

    result = all_leads[:max_leads]
    print(f"\n[scraper] Done - scraped {len(result)} unique profiles")
    return result

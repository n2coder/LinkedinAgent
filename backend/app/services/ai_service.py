import json
import random
from urllib.parse import quote_plus

from openai import OpenAI
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..models.ai_usage import AIActionType
from .usage_tracker import (
    BudgetExceededError,
    check_daily_budget,
    track_usage,
)

client = OpenAI(api_key=settings.OPENAI_API_KEY)

MODEL = "gpt-4o-mini"

_SYSTEM_PROMPT = (
    "You are an expert LinkedIn search strategist and outreach copywriter. "
    "Your outputs are always concise, professional, and immediately usable."
)

# LinkedIn's keywords param is plain-text search only.
# Boolean operators (AND/OR/NOT) in the URL return zero results.
# Location must be applied via LinkedIn's filter sidebar, not in the URL.
def _build_linkedin_urls(keywords: str, location: str | None) -> dict:
    """
    Build working LinkedIn people search URLs.
    LinkedIn URL format: /search/results/people/?keywords=<plain+text>
    Complex Boolean in the URL = zero results. Keep it simple.
    """
    base = "https://www.linkedin.com/search/results/people"

    # Broad: just main keywords
    broad_url = f"{base}/?keywords={quote_plus(keywords)}&origin=GLOBAL_SEARCH_HEADER"

    # With location appended as plain text
    if location:
        keywords_loc = f"{keywords} {location}"
        location_url = f"{base}/?keywords={quote_plus(keywords_loc)}&origin=GLOBAL_SEARCH_HEADER"
    else:
        location_url = broad_url

    return {
        "broad_url": broad_url,
        "location_url": location_url,
    }


async def generate_boolean_query(
    user_id: int,
    db: AsyncSession,
    keywords: str,
    location: str | None,
    industry: str | None,
    experience_level: str | None,
) -> dict:
    """
    URLs are built directly from the user's own input — no AI involved in URL construction.
    AI only generates the Boolean string for manual copy-paste use in LinkedIn's search bar.
    """
    # Cost control: check daily budget
    if not await check_daily_budget(db, user_id):
        raise BudgetExceededError("Daily OpenAI budget exceeded. Try again tomorrow.")

    # Build URLs straight from user input — guaranteed to work
    urls = _build_linkedin_urls(keywords, location)

    # Ask AI only for the Boolean string (manual use) and tips
    parts = [f"Keywords: {keywords}"]
    if location:
        parts.append(f"Location: {location}")
    if industry:
        parts.append(f"Industry: {industry}")
    if experience_level:
        parts.append(f"Experience level: {experience_level}")

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"""Given these LinkedIn targeting criteria:
{chr(10).join(parts)}

Return JSON with exactly these two fields:
{{
  "boolean_query": "Boolean search string using AND, OR, NOT, quotes — for pasting into LinkedIn search bar only, never in a URL",
  "tips": "Which LinkedIn sidebar filters to apply after opening the search (Locations, Industry, etc.) — one sentence"
}}""",
            },
        ],
        temperature=0.3,
        response_format={"type": "json_object"},
    )

    usage = response.usage
    prompt_tokens = usage.prompt_tokens if usage else 0
    completion_tokens = usage.completion_tokens if usage else 0

    # Track usage
    await track_usage(
        db, user_id, AIActionType.generate_boolean_query,
        prompt_tokens, completion_tokens, MODEL,
    )

    ai = json.loads(response.choices[0].message.content.strip())

    return {
        "boolean_query": ai.get("boolean_query", ""),
        "search_url": urls["location_url"],
        "broad_url": urls["broad_url"],
        "tips": ai.get("tips", ""),
    }


async def generate_connection_message(
    user_id: int,
    db: AsyncSession,
    name: str | None,
    headline: str | None,
    industry: str | None,
) -> str:
    """Generate a personalized LinkedIn connection note (max 300 characters)."""
    # Cost control: check daily budget
    if not await check_daily_budget(db, user_id):
        raise BudgetExceededError("Daily OpenAI budget exceeded. Try again tomorrow.")

    name_str = name or "there"
    context_parts = []
    if headline:
        context_parts.append(f"Headline: {headline}")
    if industry:
        context_parts.append(f"Industry: {industry}")
    context = "\n".join(context_parts) if context_parts else "No additional context"

    target_length = random.randint(70, 230)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"""Write a LinkedIn connection request note for this person.

Rules:
- Max 300 characters (LinkedIn limit)
- Aim for about {target_length} characters, but stay natural
- Vary the length noticeably from one message to another
- Friendly, professional, NOT salesy
- Reference their role/industry naturally
- End with a clear but soft reason for connecting
- No emojis, no generic openers like "I came across your profile"

Person:
Name: {name_str}
{context}

Respond with ONLY the message text, nothing else.""",
            },
        ],
        temperature=0.7,
        max_tokens=100,
    )

    usage = response.usage
    prompt_tokens = usage.prompt_tokens if usage else 0
    completion_tokens = usage.completion_tokens if usage else 0

    # Track usage
    await track_usage(
        db, user_id, AIActionType.generate_connection_message,
        prompt_tokens, completion_tokens, MODEL,
    )

    message = response.choices[0].message.content.strip()
    return message[:300]

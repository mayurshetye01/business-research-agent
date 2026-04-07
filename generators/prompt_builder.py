import json
from typing import List, Dict
from database import get_recent_ideas, get_liked_ideas, get_disliked_ideas

def build_prompt(trends: List[str], profile: Dict) -> str:
    """Builds a rich prompt that includes feedback + recent ideas."""
    recent_ideas = get_recent_ideas(days=7)
    liked = get_liked_ideas(limit=5)
    disliked = get_disliked_ideas(limit=5)

    trends_text = "\n".join(trends) if trends else "No fresh trends today. Use general knowledge."

    recent_text = ""
    if recent_ideas:
        recent_text = "## RECENT IDEAS (DO NOT REPEAT SIMILAR CONCEPTS):\n"
        for idea in recent_ideas:
            recent_text += f"- {idea['date']}: {idea['name']} – {idea['tagline']}\n"

    liked_text = ""
    if liked:
        liked_text = "## PREVIOUSLY LIKED IDEAS (emulate their creativity, structure, or domain):\n"
        for idea in liked:
            liked_text += f"- (by {idea['user']}) {idea['name']}: {idea['tagline']}\n"

    disliked_text = ""
    if disliked:
        disliked_text = "## PREVIOUSLY DISLIKED IDEAS (AVOID these styles or domains):\n"
        for idea in disliked:
            disliked_text += f"- (by {idea['user']}) {idea['name']}: {idea['tagline']}\n"

    prompt = f"""You are an expert business strategist. Generate exactly 5 creative, non‑generic, practical business ideas for a married couple (the user and their wife) who will start the business together.

## TEAM PROFILE:
- Combined skills: {', '.join(profile['combined_skills'])}
- Total capital available: INR{profile['total_available_capital_inr']}
- Total weekly hours (both together): {profile['total_time_per_week_hours']}
- Shared interests: {', '.join(profile['shared_interests'])}
- Location: {profile['location']}
- Preferred roles: {json.dumps(profile.get('preferred_roles', {}))}

## FRESH TRENDS & NEWS:
{trends_text}

{recent_text}
{liked_text}
{disliked_text}

## CREATIVITY & CONSTRAINTS:
- Combine at least TWO unrelated trends from the list above.
- Each idea must be feasible with the given capital and total hours.
- Avoid: dropshipping, crypto, real estate flipping, generic subscription boxes, print‑on‑demand, affiliate marketing.
- Ideas must feel NEW (not recycled from past decades).

## OUTPUT FORMAT (JSON only, no extra text):
{{
  "ideas": [
    {{
      "name": "Short catchy name",
      "tagline": "One sentence value prop",
      "problem": "What customer pain does it solve?",
      "solution": "How it works (creative, low-cost)",
      "why_now": "Links to at least one trend from above",
      "estimated_first_month_cost_usd": number,
      "time_to_launch_days": number,
      "role_split": "e.g., Alex builds MVP, Jamie handles customer discovery"
    }}
  ]
}}

Generate exactly 5 ideas now."""

    return prompt
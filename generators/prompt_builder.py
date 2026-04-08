import json
from typing import List, Dict
from database import get_recent_ideas, get_liked_ideas, get_disliked_ideas

def build_prompt(trends: List[str], profile: Dict) -> str:
    """Builds a rich prompt that includes feedback + recent ideas."""
    recent_ideas = get_recent_ideas(days=7)
    liked = get_liked_ideas(limit=5)
    disliked = get_disliked_ideas(limit=5)

    trends_text = "\n".join(f"- {t}" for t in trends) if trends else "No fresh trends today. Rely on general market knowledge."

    recent_text = ""
    if recent_ideas:
        recent_text = "## RECENT IDEAS ALREADY GENERATED (DO NOT REPEAT OR CLOSELY RESEMBLE THESE):\n"
        for idea in recent_ideas:
            recent_text += f"- [{idea['date']}] {idea['name']} — {idea['tagline']}\n"

    liked_text = ""
    if liked:
        liked_text = (
            "## IDEAS THIS USER HAS LIKED (study WHY they are compelling — emulate the thinking style, "
            "the niche specificity, or the clever market insight, NOT the domain itself):\n"
        )
        for idea in liked:
            liked_text += f"- {idea['name']}: {idea['tagline']}\n"

    disliked_text = ""
    if disliked:
        disliked_text = (
            "## IDEAS THIS USER HAS DISLIKED (avoid these styles, domains, and levels of abstraction):\n"
        )
        for idea in disliked:
            disliked_text += f"- {idea['name']}: {idea['tagline']}\n"

    prompt = f"""You are a contrarian business strategist who specializes in finding asymmetric opportunities — ideas that look small from the outside but have deep, defensible moats because they require local knowledge, specific skills, or cultural context that outsiders can't easily replicate.

Your job: Generate exactly 5 business ideas for this specific founding team. Generic ideas are a failure. If the idea could appear in a listicle titled "Top 10 Business Ideas for 2025", reject it and think harder.

---

## WHO THEY ARE (USE THIS DEEPLY — not just as a checklist):
- **Skills**: {', '.join(profile['combined_skills'])}
- **Capital**: ₹{profile['total_available_capital_inr']} total
- **Time**: {profile['total_time_per_week_hours']} hrs/week combined (both founders)
- **Interests**: {', '.join(profile['shared_interests'])}
- **Location**: {profile['location']}
  → Tier 3 city in Goa: think about what this means. Goa has year-round tourist infrastructure, a large expat/NRI community, a growing remote-worker population, Portuguese colonial heritage, strong fishing/agriculture economy, and chronic underservice in B2B and professional services. Use this.
- **Founder dynamic**: Married couple — low communication overhead, high trust, willing to play to each other's strengths
- **Preferred roles**: {json.dumps(profile.get('preferred_roles', {}))}

---

## TODAY'S FRESH SIGNALS (TRENDS, NEWS, REDDIT, HN):
{trends_text}

---

{recent_text}
{liked_text}
{disliked_text}

---

## YOUR IDEATION CONSTRAINTS (follow all of them):

**Cross-pollination required**: Each idea MUST visibly combine at least 2 unrelated inputs — a trend from above + a local Goa/India context, OR two trends from different industries/domains. Name the combination explicitly in `why_now`.

**Specificity test**: Every idea must pass this test — could you name the first 10 customers and how you'd reach them? If the target market is "anyone who needs X", it fails. Rewrite until it's a specific, reachable segment.

**Unfair advantage**: Each idea must use something about THIS team (their skills, their location, their relationship) that makes them better positioned than a random founder. Generic = rejected.

**Viable unit economics**: Estimate how many customers/units/projects are needed per month to break even. If the math requires millions of users, reject the idea.

**Avoid these tired categories entirely**: dropshipping, crypto/NFT/Web3, real estate flipping, generic SaaS with no distribution insight, print-on-demand, affiliate marketing, generic content creation, tutoring apps, generic e-commerce stores.

**India-specific lens**: Consider UPI/digital payments adoption, ONDC, DPIIT startup recognition, government PLI schemes, the bharat vs metro divide, jugaad innovation potential, and the specific dynamics of Goa (tourism, expats, agriculture, fisheries, Portuguese legal/land legacy).

---

## CREATIVE TECHNIQUES TO USE (pick different ones for different ideas):
- **Unbundle**: Take something that exists only as part of a larger service and offer it standalone.
- **Re-bundle**: Take 3–4 things people hire different vendors for and offer as one.
- **Arbitrage**: Identify where skills/services are expensive in one market and cheap in your location.
- **Platform + services**: Build a small software tool that also anchors a service business.
- **Community-led**: Build the community first, monetize second.
- **Picks and shovels**: Instead of competing in a hot market, sell tools to those competing.

---

## OUTPUT FORMAT (strict JSON, no markdown, no preamble, no explanation outside the JSON):
{{
  "ideas": [
    {{
      "name": "Specific, evocative name (not a generic descriptor)",
      "tagline": "One sentence: who it's for + what pain it kills + how it's different",
      "the_insight": "The non-obvious observation or arbitrage that makes this work — what most people miss",
      "problem": "Concrete customer pain with a specific example of who suffers it",
      "solution": "Exactly how it works, step by step, in plain language",
      "why_now": "Which 2+ trends/signals from the list above make this timely, and why it didn't work 3 years ago",
      "first_10_customers": "Who are they specifically, and how do you get them in the first 30 days"
    }}
  ]
}}

Generate exactly 5 ideas now. Think slowly. Reject the first obvious answer for each idea and go one level deeper."""

    return prompt
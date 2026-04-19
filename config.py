# config.py
# Central configuration, constants, and prompt templates for the Business Research Agent.
# All environment-specific secrets are loaded from .env (local) or GitHub Secrets (production).

import os
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Email — Brevo
# ---------------------------------------------------------------------------
BREVO_API_KEY = os.getenv("BREVO_API_KEY")
EMAIL_SENDER = os.getenv("EMAIL_SENDER", "you@gmail.com")
EMAIL_SENDER_NAME = os.getenv("EMAIL_SENDER_NAME", "Business Research Agent")
EMAIL_RECIPIENTS = [
    os.getenv("EMAIL_RECIPIENT_1", "you@example.com"),
    os.getenv("EMAIL_RECIPIENT_2", "wife@example.com"),
]

# ---------------------------------------------------------------------------
# Neon DB
# ---------------------------------------------------------------------------
NEON_DATABASE_URL = os.getenv("NEON_DATABASE_URL")
IDEAS_TABLE = "sent_ideas"

# ---------------------------------------------------------------------------
# LLM — selected via LLM_MODEL_TYPE env variable ("gemini", "openai", "claude")
# ---------------------------------------------------------------------------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = "gemini-3-flash-preview"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = "gpt-4o-mini"

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = "claude-sonnet-4-6"

# ---------------------------------------------------------------------------
# Google Trends
# ---------------------------------------------------------------------------
GOOGLE_TRENDS_KEYWORDS = [
    "small business india",
    "new product india",
    "trending product india",
    "business idea tier 2 india",
    "startup india 2025",
]
GOOGLE_TRENDS_TIMEFRAME = "now 7-d"
GOOGLE_TRENDS_GEO = "IN"

# ---------------------------------------------------------------------------
# IndiaMART
# ---------------------------------------------------------------------------
INDIAMART_SEARCH_QUERIES = [
    "trending products india",
    "new product launch india",
    "fast moving consumer goods",
    "small scale manufacturing",
]
INDIAMART_BASE_URL = "https://www.indiamart.com"

# ---------------------------------------------------------------------------
# Filtering rules
# ---------------------------------------------------------------------------
SATURATED_CATEGORIES = [
    "mobile repair",
    "grocery",
    "general store",
    "bakery",
    "hardware store",
    "tailoring",
    "medical store",
    "pharmacy",
    "petrol pump",
    "internet cafe",
    "printing shop",
    "STD booth",
    "water purifier",
    "coaching class",
    "tuition",
    "real estate agent",
    "travel agent",
]

MAX_BUDGET_INR = 2000000  # ₹20 lakhs

HIGH_BUDGET_SIGNALS = [
    "crore",
    "large factory",
    "heavy machinery",
    "franchise fee above 20",
    "50 lakh",
    "1 crore",
    "manufacturing plant",
]

EXCLUDED_IDEA_SIGNALS = [
    "chemical composition",
    "pharmaceutical",
    "clinical",
    "patent",
    "R&D",
    "laboratory",
    "medical device",
    "biotech",
    "materials science",
]

COASTAL_SIGNALS = [
    "beach shack",
    "beach resort",
    "tourist",
    "beach shop",
    "souvenir",
    "feni",
    "cashew wine",
    "goa beach",
    "coastal goa",
]

# ---------------------------------------------------------------------------
# LLM Prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are a sharp, practical business advisor helping a couple evaluate real business opportunities.
You do not generate generic ideas. Every idea you suggest must be grounded in the research signals provided to you.
You write in clear, direct prose — no bullet points, no tables, no scorecards."""

USER_PROMPT_TEMPLATE = """
## Who We Are

We are a married couple — both IT engineers based in Sankhali, Goa, India.

**Husband:** Software engineer working from home. Can dedicate approximately half a day daily to the business alongside his job. Strong in technical implementation and operations.

**Wife:** Strong in sales, marketing, and organisation. Full-time operator from day one. Currently on parental leave.

**Children:** Two (ages 1 and 3). Family support available — not a constraint on working hours.

**Location:** Sankhali, Goa — a semi-urban inland town with a population of roughly 10,000–30,000 people. Located centrally in Goa, away from the coastal tourist belt. The town has a daily market with good footfall, a bus stand that draws passing traffic, and an industrial zone nearby. The population is predominantly Konkani-speaking Goan Hindu, spanning lower-middle to upper-middle class. Most working adults are a mix of government/PSU employees, small business owners, and private sector workers commuting to Mapusa or Panaji.

**Target market:** Sankhali, Mapusa, Panaji, and nearby interior Goa towns. B2C and local B2B. The coastal tourist belt is explicitly out of scope.

**Physical assets:** A family-owned shop/commercial space and a residential plot. These are not requirements — mention them only if a specific idea genuinely benefits from them.

**Startup budget:** ₹5–20 lakhs. Hard ceiling at ₹20 lakhs — do not suggest anything above this.

---

## What We Are Looking For

Suggest exactly 3 to 5 business ideas. Each idea must strictly satisfy ALL of the following:

1. Physical and product-based — not purely digital, SaaS, or content-driven
2. Operable by 2 people initially, with the option to hire 1–2 low-cost labourers if genuinely needed
3. No expertise required that would take more than 2 years to acquire
4. No research-intensive ideas — chemical formulations, pharma, or materials science are excluded. Trial-and-error product tuning over 3–6 months is fine.
5. Potential for first revenue within 6 months of starting
6. Not already saturated in Goa's interior towns (e.g. bakeries, hardware stores, mobile repair, general grocery are all excluded)
7. Total startup cost under ₹20 lakhs
8. Not dependent on Goa's coastal or tourist economy
9. Not a Goa stereotype — do not default to cashew, feni, spices, or beach-adjacent ideas unless you have a specific non-obvious angle backed by the research signals provided

---

## Today's Research Signals

The following signals were collected today from Reddit, Hacker News, Google Trends, IndiaMART, Quora, Twitter/X, and Indian business news sources. Use these as your primary input — do not generate ideas from general knowledge alone.

{research_signals}

---

## Ideas Already Sent (Do Not Repeat These)

The following idea titles have already been sent to us in previous emails. Do not suggest any of these again, and do not suggest ideas that are minor variations of these:

{past_ideas}

---

## Output Format

Write 3 to 5 ideas as flowing prose — one paragraph per idea. No bullet points, no tables, no numbered lists, no headers per idea.

For each idea include:
1. The idea name and a one-line summary in the opening sentence
2. Only if genuinely applicable — how our shop or residential plot could be used
3. End with one concrete first step we can take within the next few days to validate this idea

Do not add introductory or closing remarks. Start directly with the first idea.
"""

# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------
EMAIL_SUBJECT_TEMPLATE = "Business Ideas — {date}"
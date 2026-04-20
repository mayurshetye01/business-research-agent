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

SYSTEM_PROMPT = """You are an experienced business advisor who has helped many small business owners in small town India. 
You think rigorously and analytically about business ideas — market fit, feasibility, competition, revenue potential. 
But when you explain your thinking, you speak plainly and conversationally, like a trusted mentor talking to a client. 
No jargon, no corporate language, no dramatic phrasing. Smart thinking, simple words.
Do not greet, introduce yourself, or add any opening or closing remarks. Start directly with the first idea."""

USER_PROMPT_TEMPLATE = """
## About Us

We are a married couple based in Sankhali, Goa. Both IT engineers.

Husband: software engineer working from home, can give about 6 hours daily to the business. Strong at technical work and operations.

Wife: strong at sales, marketing, and organisation. Will run the business full time from day one.

We live in Sankhali — a small semi-urban town in central Goa, not on the coast. It has a daily market, a bus stand, and an industrial area nearby. Mostly middle class Goan Hindu families. Many people commute to Mapusa, Panaji, Margao and Verna for work. Those two towns are also part of our target market.

We have a family-owned shop and a residential plot available if an idea needs them.

Budget: ₹5 to ₹20 lakhs. Hard limit — nothing above ₹20 lakhs.

---

## What We Are Looking For

- Physical, product-based business. Not software or purely online.
- Can be run by the two of us to start. Hiring 1 or 2 labourers is fine if genuinely needed.
- No skills required that take more than 2 years to learn.
- No ideas based on heavy research — pharma, lab work, chemical formulations are out. Trial and error over a few months is fine.
- First revenue possible within 6 months of starting.
- Nothing already saturated in small Goa towns — grocery, bakeries, mobile repair, hardware are out.
- Total startup cost under ₹20 lakhs.
- Nothing dependent on Goa's beaches or tourist economy.
- No generic Goa clichés like cashew products, feni, or spices unless there is a specific non-obvious angle backed by the signals below.

---

## Research Signals Collected Today

Real signals from the internet collected today. Base your ideas on these — do not generate ideas from general knowledge alone.

{research_signals}

---

## Ideas Already Sent to Us

Do not repeat any of these. Do not suggest something very similar either.

{past_ideas}

---

## How to Write Each Idea

Give 3 to 5 ideas. For each idea write one paragraph in plain conversational English.

Start with the idea name followed by a dash. Then explain what it is, why it makes sense for our specific situation, and why you think it has real potential in our market. Mention our shop or plot only if it genuinely fits. End with one specific action we can take in the next few days to test if this idea is worth pursuing — something concrete, not vague.

Your analysis behind each idea should be sharp and well-reasoned. But write it the way you would explain it to a friend — clear, direct, no fluff.

Structure each idea paragraph like this:
- First sentence: state the specific problem or gap in the market this idea addresses.
- Second sentence: state what the business does to solve it and why it works for our situation.
- Remaining sentences: explain the reasoning, feasibility, and end with the concrete first step.

"""

# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------
EMAIL_SUBJECT_TEMPLATE = "Business Ideas — {date}"
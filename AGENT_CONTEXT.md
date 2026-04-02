# AGENT_CONTEXT.md
# Research Agent — Full Context for Coding Assistants

> This file is for AI coding assistants (GitHub Copilot, Claude, GPT, etc.).
> Read this before modifying any code. It covers intent, architecture,
> design decisions, and conventions.

---

## 1. What This Project Is

A personal business research agent for a specific user:
- IT engineer couple moving from Germany to Goa, India in ~6 months
- Budget: ₹10–15 lakh INR. Team: 2 people, max 3 workers.
- Key interests: EV battery reconditioning, second-life EV batteries, solar
  performance monitoring, small-scale manufacturing, SME opportunities in India
- NOT interested in: tech startups, EV charging stations, solar installation

The agent runs on a daily schedule (7am IST), collects data from Reddit (via Tavily),
web search, and news, sends everything to an LLM for deep analysis, generates an HTML
report, and emails it to two recipients. Feedback (👍/👎) is collected via HTTP links
in the email pointing to the deployed Flask server.

---

## 2. Architecture Overview

```
scheduler.py           ← Render entry point. Runs Flask + APScheduler together.
    │
    ├── APScheduler    ← Fires run_pipeline() daily at 7:00 AM IST (01:30 UTC)
    │
    └── Flask (web/app.py)
            ├── GET /health                     ← UptimeRobot keep-alive ping
            ├── GET /feedback?id=X&vote=up|down ← Email feedback links
            └── GET /run?token=SECRET           ← Manual trigger from browser

main.py  run_pipeline()
    ├── collectors/reddit_via_tavily_collector.py  ← Reddit content via Tavily
    ├── collectors/tavily_collector.py              ← General web search
    ├── collectors/news_collector.py                ← NewsAPI
    ├── memory/store.py                             ← Neon PostgreSQL
    ├── analyser/llm.py                             ← Gemini or Claude
    ├── report/builder.py                           ← HTML report generator
    └── email/sender.py                             ← Resend email API
```

**Deployment:** Render free tier web service. Single process runs Flask + APScheduler.
**Database:** Neon (PostgreSQL). Persistent across restarts — no SQLite.
**Email:** Resend HTTP API (not SMTP — Render blocks outbound SMTP on free tier).
**Keep-alive:** UptimeRobot pings /health every 5 minutes to prevent Render sleep.

---

## 3. Environment Variables

All secrets live in `.env` (local) or Render dashboard (production).
Never in `config.yaml` or committed to git.

| Variable | Description |
|---|---|
| `NEON_DATABASE_URL` | Neon PostgreSQL connection string |
| `RESEND_API_KEY` | Resend email API key |
| `RENDER_APP_URL` | Public Render URL — used to build feedback links in emails |
| `RUN_TOKEN` | Secret token for GET /run endpoint |
| `PORT` | HTTP port (auto-set by Render; defaults to 5001 locally) |

See `.env.example` for format.

---

## 4. Key Design Decisions (Do Not Change Without Good Reason)

### 4.1 Single process: Flask + APScheduler together
`scheduler.py` runs both in one process. APScheduler runs in a background thread.
Flask blocks the main thread. Do not split into separate processes — Render free
tier only supports one web service.

### 4.2 Single LLM call per run
All collected items are sent to the LLM in ONE call. This allows the LLM to
connect dots ACROSS items. Do not split into per-item calls.

### 4.3 LLM must return valid JSON array only
System prompt strictly instructs JSON-only output. `_parse_response()` defensively
strips markdown code fences (Gemini sometimes adds them). Always end prompts with:
"Return ONLY a valid JSON array. Nothing else."

### 4.4 Feedback via plain HTTP links in email
Email clients cannot run JavaScript. Feedback is collected via plain anchor tags:
`<a href="https://app.onrender.com/feedback?id=X&vote=up">👍 Useful</a>`
No JavaScript, no form — just a GET request when the user clicks the link.

### 4.5 Reddit replaced by Reddit-via-Tavily
Reddit API approval is pending. `reddit_via_tavily_collector.py` searches
`site:reddit.com` queries via Tavily. Same output schema as the original
`reddit_collector.py`. Swap back when Reddit API is approved by changing
the import in `main.py`.

### 4.6 No SQLite — Neon PostgreSQL only
Render free tier has no persistent disk. SQLite would be wiped on every deploy.
All persistence is via Neon. `MemoryStore` reads `NEON_DATABASE_URL` from env.

### 4.7 Email sender uses Brevo HTTP API
Brevo is used because Render free tier blocks all outbound SMTP ports (25/465/587).
Brevo sends via HTTPS (port 443) — never blocked. Free tier: 300 emails/day.
No custom domain required — only verify your sender email address in Brevo once.
Env vars: BREVO_API_KEY, BREVO_SENDER_EMAIL, BREVO_SENDER_NAME.

---

## 5. Finding Schema

Every finding dict must have these keys:
```python
{
    "id": str,              # 8-char UUID fragment, assigned by _parse_response()
    "title": str,           # max ~10 words
    "summary": str,         # 2-3 sentences, casual tone
    "deep_analysis": str,   # 4-6 sentences, connected to user context
    "so_what": str,         # 2-3 sentences, actionable
    "relevance_tag": str,   # "🟢 High", "🟡 Medium", or "🔴 Tangential"
    "relevance_score": int, # 1-10
    "topics": list[str],
    "sources": list[str],   # URLs
    "memory_note": str,     # empty string if no memory connection
}
```

---

## 6. PostgreSQL Schema (Neon)

```sql
CREATE TABLE raw_items (
    id           TEXT PRIMARY KEY,   -- SHA256 hash of URL or title::source
    title        TEXT,
    content      TEXT,
    url          TEXT,
    source       TEXT,
    collected_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE findings (
    id              TEXT PRIMARY KEY,
    title           TEXT NOT NULL,
    summary         TEXT,
    deep_analysis   TEXT,
    so_what         TEXT,
    relevance_tag   TEXT,
    relevance_score INTEGER,
    topics          JSONB,
    sources         JSONB,
    memory_note     TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    feedback        TEXT DEFAULT NULL   -- "up", "down", or NULL
);

CREATE TABLE feedback_log (
    finding_id  TEXT,
    vote        TEXT,
    voted_at    TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (finding_id, voted_at)
);
```

Tables are auto-created on first run by `MemoryStore.init_db()`.

---

## 7. LLM Provider System

Switch with one line in `config.yaml`:
```yaml
llm:
  provider: "gemini"    # or "claude"
```

| Provider | SDK | Free? | Notes |
|---|---|---|---|
| `gemini` | `google-genai` | Yes | `gemini-2.0-flash`. System prompt via `system_instruction` param. |
| `claude` | `anthropic` | No | `claude-opus-4-6`. System prompt via native `system=` param. |

Adding a new provider: add `_call_<name>()` method, add routing in `analyse()`,
add API key in `config.yaml`, document in README.

---

## 8. Raw Item Schema

All collectors return `List[Dict]` with at minimum:
```python
{
    "source": str,   # e.g. "reddit/via-tavily", "tavily/web", "newsapi/ET"
    "title": str,
    "content": str,  # truncated to ~1500 chars
    "url": str,      # empty string if not available
}
```

---

## 9. CLI Interface (local testing)

```bash
python main.py                                      # full run
python main.py --topics "water ATM India"           # extra topics
python main.py --skip-reddit --skip-news            # Tavily only
python main.py --skip-tavily --skip-news            # Reddit-via-Tavily only
```

Note: `python main.py` runs the pipeline once and exits.
`python scheduler.py` starts the long-running process for deployment.

---

## 10. Conventions

- Python 3.9+. No walrus operator or 3.10+ features.
- All secrets from `os.environ` — never hardcoded or in config.yaml.
- `load_dotenv()` called at top of `main.py` and `scheduler.py`.
- Logging: `logging.getLogger(__name__)` in every module. INFO level.
- Collectors must catch all exceptions and log warnings — never crash pipeline.
- No `print()` statements — use logger.
- Config access: use `.get()` with defaults on nested dicts.

---

## 11. Files That Must Never Be Committed

```
.env                 # secrets
config.yaml          # contains API keys
agent_memory.db      # local SQLite remnant if any
report.html          # generated output
```

Safe to commit: `.env.example`, `config.yaml.example`.

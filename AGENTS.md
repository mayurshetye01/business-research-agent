# AGENTS.md

## Overview
This project is a personal business research agent that collects data from Reddit, news sources, and web search, analyzes it using an LLM, and generates a self-contained HTML report. The agent is designed for a specific user context (see `AGENT_CONTEXT.md`) and is run manually via CLI.

## Architecture & Data Flow
- **Entry Point:** `main.py` orchestrates the workflow (6 steps).
- **Config Loader:** `config_loader.py`: loads `config.yaml` when present; falls back to environment variables (used on Render where `config.yaml` is gitignored).
- **Collectors:**
  - `collectors/reddit_collector.py`: Fetches posts from configured subreddits using PRAW.
  - `collectors/tavily_collector.py`: Uses Tavily API for web/LinkedIn search.
  - `collectors/news_collector.py`: Uses NewsAPI for India-focused business/tech news.
- **Memory:**
  - `memory/store.py`: Handles deduplication, findings, and feedback. Uses SQLite locally; switches to PostgreSQL automatically when `DATABASE_URL` env var is set (Render/cloud).
- **Analysis:**
  - `analyser/llm.py`: Sends all new items to a single LLM call (Gemini or Claude, switchable in `config.yaml`).
- **Report:**
  - `report/builder.py`: Generates a fully self-contained `report.html`.
  - `report/email_builder.py`: Generates email-safe HTML (inline CSS, table layout, no JS) with `<a href>` feedback links pointing to the deployed web service.
- **Email:**
  - `notifier/email_sender.py`: Sends daily report via Twilio SendGrid API with `report.html` attached.
- **Feedback:**
  - `feedback_server/server.py`: Optional local HTTP server (port 5001) for dev use.
  - `app.py`: Flask web service for production (Render). Handles `GET /feedback?id=&vote=` from email links and `POST /feedback` from `report.html` JS.
- **Deployment:**
  - `render.yaml`: Defines the Render cron job (daily run) and web service (feedback API).
  - See `DEPLOYMENT.md` for full setup instructions.

## Key Conventions & Patterns
- **Single LLM Call:** All collected items are sent in one batch to the LLM for cross-item synthesis. Do not split into per-item calls.
- **Strict JSON Output:** LLM must return only a JSON array with a fixed schema. Defensive parsing is implemented for markdown-wrapped output.
- **Findings Schema:** LLM output is expected to include: `title`, `summary`, `deep_analysis`, `so_what`, `relevance_tag`, `relevance_score`, `topics`, `sources`, `memory_note`. `id` is generated in `analyser/llm.py` during parsing.
- **Prompt Size Guardrail:** `analyser/llm.py` enforces `MAX_CONTENT_CHARS` and truncates per-item content in prompts; remaining items are omitted once the cap is reached.
- **Raw Item Schema:** All collectors return dicts with at least: `source`, `title`, `content`, `url`. Additional fields are collector-specific.
- **Feedback Dual-Path:** Feedback is POSTed to the server if running, else saved to browser localStorage.
- **No Global State:** All config is passed as a dict. Use `.get()` for config access with defaults.
- **Logging:** Use `logging.getLogger(__name__)` in every module. No `print()` statements.
- **Error Handling:** Collectors must catch all exceptions and log warnings. The agent continues even if a collector fails.
- **No Scheduling:** The agent is run manually locally; no scheduler in code. On Render, scheduling is handled externally by the Render Cron Job service.
- **No External DBs:** SQLite is used locally. On Render (where the filesystem is ephemeral), `DATABASE_URL` env var triggers PostgreSQL mode in `memory/store.py`. The same SQL runs on both engines (standard `ON CONFLICT` syntax, SQLite 3.24+ / PostgreSQL 9.5+).
- **Email Feedback (cloud):** Email links use `GET /feedback?id=<id>&vote=<up|down>` on the deployed `app.py` web service — no JavaScript needed, works in all email clients.
- **Email Feedback (local):** `feedback_base_url` left empty in `config.yaml` → email builder omits feedback links; `report.html` JS still POSTs to `localhost:5001` as before.
- **Self-contained Report:** `report.html` is fully inlined (no CDN, CSS, or JS imports).

## Developer Workflows
- **Install:** `pip install -r requirements.txt`
- **Run:** `python main.py [options]`
  - `--topics ...` to add topics
  - `--config path/to/config.yaml` to run with a non-default config file
  - `--skip-reddit`, `--skip-news`, `--skip-tavily` to skip sources
  - `--no-email` to skip sending email even if SendGrid is configured
  - `--max-results` exists in CLI args but is not currently wired into collector limits
- **Open Report:** `open report.html` (macOS)
- **Feedback Server (local):** `python app.py` or `python feedback_server/server.py` (port 5001)
- **Config:** All settings and API keys in `config.yaml`. Use `config.yaml.example` as a template.
- **Deploy to Render:** See `DEPLOYMENT.md` for full step-by-step instructions.

## Integration & Extensibility
- **LLM Providers:** Switch between Gemini and Claude via `config.yaml`. Add new providers by extending `LLMAnalyser`.
- **Collectors:** Add new data sources by following the collector pattern (return list of dicts with required fields).
- **Schema:** See `AGENT_CONTEXT.md` for SQLite schema and config reference.

## Key Files & References
- `main.py`: Orchestrates the full workflow (6 steps)
- `config_loader.py`: Loads config from YAML or env vars
- `collectors/`: Data collection modules
- `analyser/llm.py`: LLM analysis logic
- `memory/store.py`: Persistence and deduplication (SQLite / PostgreSQL)
- `report/builder.py`: HTML report generation
- `report/email_builder.py`: Email-safe HTML generation
- `notifier/email_sender.py`: SendGrid email delivery
- `app.py`: Production feedback web service (Flask)
- `feedback_server/server.py`: Local-dev feedback server
- `render.yaml`: Render deployment config (cron job + web service)
- `AGENT_CONTEXT.md`: Full context, design decisions, and conventions
- `DEPLOYMENT.md`: Step-by-step Render + Neon + SendGrid setup
- `README.md`: Quick start, API key setup, and troubleshooting

## Project-Specific Notes
- Designed for a single user and context; update `business_context` in config as needed.
- Feedback history is injected into the LLM prompt to personalize future runs.
- All findings and feedback are stored locally (SQLite) or in Neon PostgreSQL (cloud).
- Do not commit `config.yaml`, `agent_memory.db`, or `report.html` to git (see `.gitignore`).


# AGENTS.md

## Overview
This project is a personal business research agent that collects data from Reddit, news sources, and web search, analyzes it using an LLM, and generates a self-contained HTML report. The agent is designed for a specific user context (see `AGENT_CONTEXT.md`) and is run manually via CLI.

## Architecture & Data Flow
- **Entry Point:** `main.py` orchestrates the workflow.
- **Collectors:**
  - `collectors/reddit_collector.py`: Fetches posts from configured subreddits using PRAW.
  - `collectors/tavily_collector.py`: Uses Tavily API for web/LinkedIn search.
  - `collectors/news_collector.py`: Uses NewsAPI for India-focused business/tech news.
- **Memory:**
  - `memory/store.py`: Handles deduplication, findings, and feedback using SQLite (`agent_memory.db`).
- **Analysis:**
  - `analyser/llm.py`: Sends all new items to a single LLM call (Gemini or Claude, switchable in `config.yaml`).
- **Report:**
  - `report/builder.py`: Generates a fully self-contained `report.html`.
- **Feedback:**
  - `feedback_server/server.py`: Optional HTTP server to persist feedback from the report to SQLite.

## Key Conventions & Patterns
- **Single LLM Call:** All collected items are sent in one batch to the LLM for cross-item synthesis. Do not split into per-item calls.
- **Strict JSON Output:** LLM must return only a JSON array with a fixed schema. Defensive parsing is implemented for markdown-wrapped output.
- **Findings Schema:** Each finding must include: `id`, `title`, `summary`, `deep_analysis`, `so_what`, `relevance_tag`, `relevance_score`, `topics`, `sources`, `memory_note`.
- **Raw Item Schema:** All collectors return dicts with at least: `source`, `title`, `content`, `url`. Additional fields are collector-specific.
- **Feedback Dual-Path:** Feedback is POSTed to the server if running, else saved to browser localStorage.
- **No Global State:** All config is passed as a dict. Use `.get()` for config access with defaults.
- **Logging:** Use `logging.getLogger(__name__)` in every module. No `print()` statements.
- **Error Handling:** Collectors must catch all exceptions and log warnings. The agent continues even if a collector fails.
- **No Scheduling:** The agent is run manually; no cron or background jobs in code.
- **No External DBs:** Only SQLite is used for persistence.
- **Self-contained Report:** `report.html` is fully inlined (no CDN, CSS, or JS imports).

## Developer Workflows
- **Install:** `pip install -r requirements.txt`
- **Run:** `python main.py [options]`
  - `--topics ...` to add topics
  - `--skip-reddit`, `--skip-news`, `--skip-tavily` to skip sources
- **Open Report:** `open report.html` (macOS)
- **Feedback Server:** `python feedback_server/server.py` (optional, for persistent feedback)
- **Config:** All settings and API keys in `config.yaml`. Use `config.yaml.example` as a template.

## Integration & Extensibility
- **LLM Providers:** Switch between Gemini and Claude via `config.yaml`. Add new providers by extending `LLMAnalyser`.
- **Collectors:** Add new data sources by following the collector pattern (return list of dicts with required fields).
- **Schema:** See `AGENT_CONTEXT.md` for SQLite schema and config reference.

## Key Files & References
- `main.py`: Orchestrates the full workflow
- `collectors/`: Data collection modules
- `analyser/llm.py`: LLM analysis logic
- `memory/store.py`: Persistence and deduplication
- `report/builder.py`: HTML report generation
- `feedback_server/server.py`: Feedback persistence
- `AGENT_CONTEXT.md`: Full context, design decisions, and conventions
- `README.md`: Quick start, API key setup, and troubleshooting

## Project-Specific Notes
- Designed for a single user and context; update `business_context` in config as needed.
- Feedback history is injected into the LLM prompt to personalize future runs.
- All findings and feedback are stored locally; no cloud or external services beyond APIs.
- Do not commit `config.yaml`, `agent_memory.db`, or `report.html` to git (see `.gitignore`).


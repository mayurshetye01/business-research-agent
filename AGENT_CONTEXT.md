# AGENT_CONTEXT.md
# Research Agent — Full Context for Coding Assistants

> This file is intended for AI coding assistants (GitHub Copilot, Claude, GPT, etc.).
> Read this before making any modifications to the codebase.
> It describes the full intent, architecture, design decisions, and conventions of this project.

---

## 1. What This Project Is

A **personal business research agent** built for a specific user:
- IT engineer couple moving from Germany to Goa, India in ~6 months
- Researching business opportunities to start with a budget of ₹10–15 lakh INR
- Key interest areas: EV battery reconditioning, second-life EV batteries, solar performance
  monitoring, small-scale manufacturing, SME opportunities in India
- NOT interested in: tech startups, EV charging stations, solar panel installation

The agent runs on demand (`python main.py`), collects data from Reddit, web search, and news,
sends everything to an LLM for deep analysis, and generates a self-contained `report.html`
that opens in the browser. There is no web server, no cloud deployment, no continuous process.

---

## 2. Architecture Overview

```
main.py  (entry point, CLI args)
    │
    ├── collectors/reddit_collector.py     ← PRAW API → Reddit posts + comments
    ├── collectors/tavily_collector.py     ← Tavily API → web search + LinkedIn public posts
    ├── collectors/news_collector.py       ← NewsAPI → India business/tech news
    │
    ├── memory/store.py                    ← SQLite: dedup, findings, feedback history
    │
    ├── analyser/llm.py                    ← LLM call → structured JSON findings
    │                                         Supports: Claude (Anthropic) + Gemini (Google)
    │
    ├── report/builder.py                  ← Generates report.html (self-contained)
    │
    └── feedback_server/server.py          ← Optional tiny HTTP server (port 5001)
                                              Persists 👍/👎 from report.html to SQLite
```

**Data flow:**
1. `main.py` reads `config.yaml`, parses CLI `--topics` arg
2. All 3 collectors run, returning lists of raw dicts
3. `memory/store.py` deduplicates against SQLite (last N days)
4. `analyser/llm.py` sends all new items to the configured LLM in one call
5. LLM returns a JSON array of structured findings
6. Findings saved to SQLite; `report/builder.py` renders `report.html`
7. User opens `report.html`, reads findings, clicks 👍/👎
8. Feedback hits `feedback_server/server.py` → saved to SQLite
9. Next run: feedback history is injected into LLM prompt to calibrate relevance

---

## 3. Key Design Decisions (Do Not Change Without Good Reason)

### 3.1 Single LLM call per run
All collected items are sent to the LLM in ONE call. This is intentional:
- Allows the LLM to connect dots ACROSS items (e.g. a Reddit complaint + a news item together = one finding)
- Keeps cost predictable
- Do not split into per-item calls — cross-item synthesis is a core feature

### 3.2 LLM must return valid JSON array only
The LLM system prompt strictly instructs it to return ONLY a JSON array — no preamble,
no markdown fences, no explanation. `analyser/llm.py` has defensive stripping of
code fences in `_parse_response()` but the prompt must reinforce this constraint.
If you modify the prompt, always end with: "Return ONLY a valid JSON array. No preamble."

### 3.3 Findings have exactly these fields
Every finding dict must have these keys (others are optional):
```python
{
    "id": str,              # 8-char UUID fragment, assigned by _parse_response()
    "title": str,           # max ~10 words
    "summary": str,         # 2-3 sentences, casual tone
    "deep_analysis": str,   # 4-6 sentences, connected to user context
    "so_what": str,         # 2-3 sentences, actionable
    "relevance_tag": str,   # one of: "🟢 High", "🟡 Medium", "🔴 Tangential"
    "relevance_score": int, # 1-10
    "topics": list[str],
    "sources": list[str],   # URLs
    "memory_note": str,     # empty string if no memory connection
}
```
`report/builder.py` expects all these fields. Missing fields will render as empty strings.

### 3.4 report.html is fully self-contained
No external CDN links, no separate CSS files, no JS imports.
Everything is inlined. This means the file works offline and can be archived.
Do not add external dependencies to the report HTML.

### 3.5 Feedback is dual-path
Feedback from 👍/👎 buttons in report.html goes to:
- **Primary:** POST to `http://localhost:5001/feedback` (feedback_server/server.py)
- **Fallback:** `localStorage` in the browser if server is not running
Both paths are handled in the JS inside `report/builder.py`. Do not remove either path.

### 3.6 SQLite is the only database
No PostgreSQL, no Redis, no external services. SQLite file (`agent_memory.db`) lives
in the project root. This is intentional — simplicity, portability, no infrastructure.

### 3.7 No cron, no scheduler
The agent runs manually: `python main.py`. Do not add scheduling logic to the codebase.
The user may add a cron job externally if desired. The code should not assume it runs
on a schedule.

---

## 4. LLM Provider System

The agent supports **two LLM providers**, switchable via `config.yaml`:

```yaml
llm:
  provider: "gemini"        # "gemini" or "claude"
  gemini_model: "gemini-1.5-flash"
  claude_model: "claude-opus-4-6"
  max_tokens: 4000
  temperature: 0.3
```

### How provider switching works
`analyser/llm.py` reads `cfg["llm"]["provider"]` and routes to the appropriate
internal method: `_call_claude()` or `_call_gemini()`.

Both methods receive identical `system_prompt` and `user_prompt` strings and must
return the same raw text string (the JSON array). The parsing logic in
`_parse_response()` is shared and provider-agnostic.

### Adding a new provider
1. Add a new `_call_<provider>()` method in `LLMAnalyser`
2. Add the routing condition in `analyse()`
3. Add the API key entry in `config.yaml` under `api_keys`
4. Document it in `README.md`

### Gemini API notes
- Uses `google-generativeai` Python SDK
- Model: `gemini-1.5-flash` (free tier: 15 RPM, 1M tokens/day)
- Gemini does not have a native "system prompt" — the system prompt is prepended
  to the user message as: `"[SYSTEM]\n{system}\n\n[USER]\n{user}"`
- Gemini sometimes wraps JSON in markdown fences even when instructed not to —
  `_parse_response()` handles this defensively

### Claude API notes
- Uses `anthropic` Python SDK
- Model: `claude-opus-4-6` (best accuracy, paid)
- System prompt passed as the `system=` parameter (native support)
- More reliable at strict JSON output than Gemini

---

## 5. Configuration Reference (`config.yaml`)

```yaml
api_keys:
  anthropic: ""           # Anthropic API key (for Claude)
  gemini: ""              # Google AI Studio key (for Gemini — free)
  tavily: ""              # Tavily search API key (free tier available)
  reddit_client_id: ""    # Reddit app client ID
  reddit_client_secret: ""
  reddit_user_agent: ""   # Format: "appname/1.0 by u/username"
  newsapi: ""             # NewsAPI.org key (free tier available)

business_context: |       # CRITICAL — injected into every LLM call
  ...                     # Update this as the user's thinking evolves

base_topics: []           # Searched every run regardless of CLI args

reddit:
  subreddits: []          # List of subreddit names (without r/)
  posts_per_subreddit: 25
  min_score: 5            # Minimum Reddit upvotes to include a post

news:
  country: "in"
  language: "en"
  articles_per_topic: 5

tavily:
  results_per_query: 5
  search_depth: "advanced"   # "basic" or "advanced"
  exclude_domains: []

llm:
  provider: "gemini"         # "gemini" or "claude"
  gemini_model: "gemini-1.5-flash"
  claude_model: "claude-opus-4-6"
  max_tokens: 4000
  temperature: 0.3

report:
  output_file: "report.html"
  max_findings_in_summary: 5
  title: "Business Research Report"

memory:
  db_file: "agent_memory.db"
  dedup_window_days: 30
  max_feedback_context: 20
```

---

## 6. Raw Item Schema

Every collector returns a list of dicts. All dicts must have at minimum:

```python
{
    "source": str,    # e.g. "reddit/r/india", "tavily/web", "newsapi/Economic Times"
    "title": str,     # headline or post title
    "content": str,   # body text, truncated to ~1500 chars
    "url": str,       # source URL (empty string if not available)
}
```

Optional fields (used by specific collectors):
```python
{
    "score": int/float,     # Reddit upvotes or Tavily relevance score
    "subreddit": str,       # Reddit only
    "query": str,           # which topic query produced this item
    "published_at": str,    # NewsAPI only, ISO datetime
    "num_comments": int,    # Reddit only
}
```

The `memory/store.py` dedup uses URL as the primary hash key, falling back to
`title::source` if URL is empty.

---

## 7. SQLite Schema

### Table: `raw_items`
Stores every collected item for deduplication.
```sql
CREATE TABLE raw_items (
    id           TEXT PRIMARY KEY,   -- SHA256 hash of URL or title::source
    title        TEXT,
    content      TEXT,
    url          TEXT,
    source       TEXT,
    collected_at TEXT                -- ISO datetime UTC
);
```

### Table: `findings`
Stores LLM-produced findings and feedback.
```sql
CREATE TABLE findings (
    id              TEXT PRIMARY KEY,  -- 8-char UUID fragment
    title           TEXT NOT NULL,
    summary         TEXT,
    deep_analysis   TEXT,
    so_what         TEXT,
    relevance_tag   TEXT,
    relevance_score INTEGER,
    topics          TEXT,              -- JSON array stored as string
    sources         TEXT,              -- JSON array stored as string
    memory_note     TEXT,
    created_at      TEXT,              -- ISO datetime UTC
    feedback        TEXT DEFAULT NULL  -- "up", "down", or NULL
);
```

### Table: `feedback_log`
Audit log of all feedback votes (a finding can be re-voted).
```sql
CREATE TABLE feedback_log (
    finding_id  TEXT,
    vote        TEXT,
    voted_at    TEXT,
    PRIMARY KEY (finding_id, voted_at)
);
```

---

## 8. CLI Interface

```
python main.py [options]

Options:
  --topics TOPIC [TOPIC ...]   Extra topics to research this run only
  --config PATH                Path to config file (default: config.yaml)
  --max-results N              Override max results per source
  --skip-reddit                Skip Reddit collection
  --skip-news                  Skip NewsAPI collection
  --skip-tavily                Skip Tavily collection
```

Examples:
```bash
python main.py
python main.py --topics "solid state battery India" "agri drone Goa"
python main.py --skip-reddit --skip-news   # Tavily only, fast test
python main.py --config config_test.yaml   # use alternate config
```

---

## 9. Conventions & Coding Standards

- **Python 3.9+** — no walrus operator or 3.10+ features
- **No global state** — all config passed as `cfg: dict` to constructors
- **Logging:** use `logging.getLogger(__name__)` in every module. Log level INFO.
  Use `log.warning()` for recoverable errors (API failures), `log.error()` for serious failures.
- **Error handling:** collectors must catch all exceptions and log warnings — never crash main.py.
  If a collector fails entirely, main.py continues with whatever other collectors returned.
- **Type hints:** use them on all public methods
- **No print() statements** — use the logger
- **Config access pattern:** always use `.get()` with defaults, never direct key access
  on `cfg` dicts (except top-level keys like `cfg["api_keys"]` which are always present)

---

## 10. Known Limitations & Future Improvements

- Reddit rate limit: 100 req/min. If hit, use `--skip-reddit` and retry next run.
- NewsAPI free tier: articles max 1 month old, 100 req/day, localhost only.
- Gemini JSON output: occasionally wraps in markdown fences — handled defensively.
- Feedback server must be started manually in a separate terminal.
- No automatic deduplication of *semantically similar* items (only URL/title hash).
  Future improvement: embed items and use cosine similarity for semantic dedup.
- Memory note field is LLM-generated and not verified against actual DB history.
  Future improvement: inject actual past finding titles into prompt for real cross-referencing.

---

## 11. Files That Should Never Be Committed to Git

Add these to `.gitignore`:
```
config.yaml          # contains API keys
agent_memory.db      # personal research data
report.html          # generated output
*.pyc
__pycache__/
.env
```

Provide `config.yaml.example` (with placeholder values) for sharing.

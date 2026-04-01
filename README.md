# 🔍 Business Research Agent

A personal AI-powered research agent that collects data from Reddit, news sources,
and web search every time you run it — analyses everything using an LLM — and produces
a clean HTML report with findings, deep analysis, and thumbs up/down feedback.

Supports two LLM providers, switchable via a single line in `config.yaml`:
- **Google Gemini 1.5 Flash** — free tier, recommended for getting started
- **Anthropic Claude Opus** — paid, higher accuracy, recommended for production use

---

## Project Structure
```
research_agent/
├── main.py                      ← Entry point — run this
├── config.yaml                  ← All configuration and API keys
├── config.yaml.example          ← Safe-to-commit template (no real keys)
├── requirements.txt
├── AGENT_CONTEXT.md             ← Full context for AI coding assistants
├── .gitignore
│
├── collectors/
│   ├── reddit_collector.py      ← Fetches Reddit posts via PRAW
│   ├── tavily_collector.py      ← Web search via Tavily API
│   └── news_collector.py        ← News articles via NewsAPI
│
├── analyser/
│   └── llm.py                   ← LLM analysis engine (Gemini + Claude)
│
├── memory/
│   └── store.py                 ← SQLite: dedup, findings, feedback
│
├── report/
│   └── builder.py               ← Generates report.html
│
├── feedback_server/
│   └── server.py                ← Optional: persists 👍👎 clicks to SQLite
│
├── agent_memory.db              ← Auto-created on first run
└── report.html                  ← Output — open in browser after each run
```

---

## Quick Start

### 1. Prerequisites

- Python 3.9 or higher
- pip

### 2. Install dependencies
```bash
cd research_agent
pip install -r requirements.txt
```

### 3. Choose your LLM provider and get API keys

**Recommended for getting started: Google Gemini (free)**

Set in `config.yaml`:
```yaml
llm:
  provider: "gemini"
```

Then fill in `api_keys.gemini` — see the API Keys section below.

**When ready for higher accuracy: switch to Claude**

Set in `config.yaml`:
```yaml
llm:
  provider: "claude"
```

Then fill in `api_keys.anthropic`.

### 4. Run the agent
```bash
# Basic run — uses topics from config.yaml
python main.py

# Add extra topics for this run only
python main.py --topics "agri drone India" "water ATM rural SME"

# Skip a source if you're rate-limited
python main.py --skip-reddit
python main.py --skip-news

# Quick test (Tavily only, fast and cheap)
python main.py --skip-reddit --skip-news
```

### 5. Open the report

After the run completes, open `report.html` in your browser:
```bash
# macOS
open report.html

# Windows
start report.html

# Linux
xdg-open report.html
```

### 6. (Optional) Start the feedback server

In a separate terminal, start the feedback server before reading the report.
This persists your 👍/👎 clicks to the SQLite database so the agent learns over time.
```bash
python feedback_server/server.py
```

Then click 👍 or 👎 on any finding in the report. Without the server running,
feedback is saved to browser localStorage instead (still works, but not persisted to DB).

---

## LLM Providers

### Google Gemini 1.5 Flash — Free
Recommended while setting up the project and testing.

**Pros:** Free tier (15 requests/minute, 1 million tokens/day), no credit card required,
large context window handles all collected items in one call.

**Cons:** Slightly less reliable at strict JSON output than Claude. The code handles
this defensively, but occasional empty results can occur.

**How to get the key:**
1. Go to https://aistudio.google.com/app/apikey
2. Click **Create API key** — takes 2 minutes, no credit card needed
3. Paste the key into `config.yaml` under `api_keys.gemini`
4. Set `llm.provider: "gemini"` in `config.yaml`

**Cost:** Free for typical usage volumes.

---

### Anthropic Claude Opus — Paid, Higher Accuracy
Recommended when you want the best quality analysis.

**Pros:** More reliable structured JSON output, better dot-connecting across findings,
stronger at following nuanced instructions in the system prompt.

**Cons:** Paid. Approximately $0.15–$0.25 per agent run.

**How to get the key:**
1. Go to https://console.anthropic.com
2. Sign up / log in
3. Go to **API Keys** → **Create Key**
4. Paste the key into `config.yaml` under `api_keys.anthropic`
5. Set `llm.provider: "claude"` in `config.yaml`

**Cost:** ~$0.015 per 1K input tokens. Typical run uses 5,000–15,000 tokens → ~$0.10–$0.25.

---

### Switching Between Providers

Only one line in `config.yaml` needs to change:
```yaml
llm:
  provider: "gemini"    # ← change to "claude" to switch
  gemini_model: "gemini-1.5-flash"
  claude_model: "claude-opus-4-6"
  max_tokens: 4000
  temperature: 0.3
```

No code changes required. Both providers use the same prompt, the same output format,
and the same report — the switch is fully transparent.

---

## Other API Keys — How to Get Them

### Tavily — REQUIRED (web search + LinkedIn discovery)
Tavily is a search API built for AI agents. Much better than raw scraping.

1. Go to https://tavily.com
2. Sign up for a free account
3. Go to your dashboard → copy your API key
4. Paste into `config.yaml` under `api_keys.tavily`

**Free tier:** 1,000 searches/month — sufficient for daily runs.

---

### Reddit (PRAW) — REQUIRED for Reddit collection
Reddit requires you to register a "script app" to use their API.

1. Log in to Reddit at https://reddit.com
2. Go to https://www.reddit.com/prefs/apps
3. Scroll down and click **"create another app..."**
4. Fill in:
   - **Name:** `research_agent` (or anything)
   - **Type:** Select **script**
   - **Redirect URI:** `http://localhost:8080`
5. Click **Create app**
6. You will see:
   - Under the app name: a short string — this is your **client_id**
   - **secret:** this is your **client_secret**
7. Fill in `config.yaml`:
```yaml
   reddit_client_id: "the short string under your app name"
   reddit_client_secret: "the secret string"
   reddit_user_agent: "research_agent/1.0 by YOUR_REDDIT_USERNAME"
```

**Cost:** Free. Rate limit: 100 requests/minute.

---

### NewsAPI — REQUIRED for news collection

1. Go to https://newsapi.org
2. Click **Get API Key** → register a free account
3. Your API key is shown on the dashboard
4. Paste into `config.yaml` under `api_keys.newsapi`

**Free tier:** 100 requests/day, articles up to 1 month old.
**Note:** Free tier only works on localhost. Perfect for local use.

---

## Customising Your Research

### Changing the LLM provider
Edit `llm.provider` in `config.yaml` — `"gemini"` or `"claude"`.

### Changing base topics
Edit `base_topics` in `config.yaml`. These are searched on every run.

### Changing your business context
Edit `business_context` in `config.yaml`. This is injected into every LLM call
and is the single most important thing to keep accurate. Update it as your thinking evolves.

### Adjusting LLM behaviour
- `llm.temperature`: Lower (0.1–0.3) = more consistent, focused analysis.
  Higher (0.5–0.7) = more creative, exploratory.
- `llm.gemini_model`: Default is `gemini-1.5-flash`. You can also try `gemini-1.5-pro`
  for better quality (still free but slower and lower rate limits).
- `llm.claude_model`: Default is `claude-opus-4-6`. Use `claude-haiku-4-5-20251001`
  for faster, cheaper Claude runs.

### Adding Reddit subreddits
Edit `reddit.subreddits` in `config.yaml`.

---

## Running in IntelliJ IDEA

1. Open IntelliJ → **File → Open** → select the `research_agent` folder
2. IntelliJ will detect it as a Python project
3. Set up the Python interpreter:
   - Go to **File → Project Structure → SDK**
   - Add your Python 3.9+ interpreter
4. Install dependencies:
   - Open the terminal in IntelliJ (**View → Tool Windows → Terminal**)
   - Run: `pip install -r requirements.txt`
5. To run:
   - Right-click `main.py` → **Run 'main'**
   - Or use the terminal: `python main.py`
6. To add CLI arguments in IntelliJ:
   - Right-click `main.py` → **Modify Run Configuration**
   - Add to **Parameters:** `--topics "your topic here"`

---

## Troubleshooting

### "No new findings today" on first run
Normal if the dedup window filtered everything. Run with `--skip-reddit`
to test just Tavily and NewsAPI first, then add Reddit back.

### Gemini returns empty findings or malformed JSON
Gemini occasionally wraps JSON in markdown code fences despite being told not to.
The code handles this defensively, but if it persists, try lowering `temperature`
to `0.1` in config, or switch to `provider: "claude"` for more reliable output.

### Reddit rate limit errors
Reddit allows 100 requests/minute. If you hit limits, run with `--skip-reddit`
and try again the next day. You can also reduce `posts_per_subreddit` in config.

### LLM returns empty findings
This can happen if all collected content is very low quality or too similar to
recently seen items. Try reducing `dedup_window_days` in config, or add more
specific topics via `--topics`.

### Feedback not persisting to database
Make sure `feedback_server/server.py` is running in a separate terminal before
clicking 👍/👎. If not running, votes are saved to browser localStorage and will
still appear next time you open the same `report.html` file.

---

## How the Agent Learns Over Time

Every time you click 👍 or 👎 on a finding:
- The vote is saved to `agent_memory.db`
- On the next run, the LLM receives a summary of what you've liked and disliked
- It uses this to calibrate relevance scoring — surfacing more of what you act on

After 2–3 weeks of regular use, the agent becomes meaningfully personalised.

---

## Estimated API Costs Per Run

| Service       | Usage per run     | Cost              |
|---------------|-------------------|-------------------|
| Gemini Flash  | ~10,000 tokens    | Free              |
| Claude Opus   | ~10,000 tokens    | ~$0.15–$0.25      |
| Tavily        | ~20–30 searches   | Free tier         |
| Reddit        | ~200 API calls    | Free              |
| NewsAPI       | ~20 requests      | Free tier         |

**With Gemini: effectively free.**
**With Claude: ~$0.20 per run.**

---

## Files That Should Not Be Committed to Git

The `.gitignore` already covers these, but be aware:
- `config.yaml` — contains your API keys
- `agent_memory.db` — your personal research data
- `report.html` — generated output

Use `config.yaml.example` as a safe template to share or commit.
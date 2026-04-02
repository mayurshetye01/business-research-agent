# 🔍 Business Research Agent

A personal AI-powered research agent that runs daily at 7am IST, collects data
from Reddit (via Tavily), web search, and news — analyses everything using an LLM —
and emails a clean HTML report with findings, deep analysis, and 👍/👎 feedback links.

Deployed on Render (free tier). Database on Neon (free tier). Email via Resend (free tier).

---

## Project Structure

```
research_agent/
├── scheduler.py                 ← Render entry point — Flask + APScheduler
├── main.py                      ← Core pipeline (also runnable directly for local testing)
├── config.yaml                  ← Data source API keys + all non-secret config
├── config.yaml.example          ← Safe-to-commit template
├── .env.example                 ← Environment variable template (copy to .env)
├── requirements.txt
├── Procfile                     ← Render: web: python scheduler.py
├── render.yaml                  ← Render service config
├── AGENT_CONTEXT.md             ← Full context for AI coding assistants
│
├── collectors/
│   ├── reddit_via_tavily_collector.py  ← Reddit content via Tavily (active)
│   ├── reddit_collector.py             ← Direct Reddit API (swap in when approved)
│   ├── tavily_collector.py             ← General web search
│   └── news_collector.py               ← NewsAPI
│
├── analyser/
│   └── llm.py                   ← Gemini + Claude dual-provider LLM engine
│
├── memory/
│   └── store.py                 ← Neon PostgreSQL (dedup, findings, feedback)
│
├── report/
│   └── builder.py               ← HTML report with email feedback links
│
├── email/
│   └── sender.py                ← Resend HTTP API email delivery
│
└── web/
    └── app.py                   ← Flask: /feedback, /run, /health
```

---

## How It Works

1. **APScheduler** fires `run_pipeline()` every day at 7:00 AM IST
2. Agent collects from Reddit (via Tavily), web search (Tavily), and News (NewsAPI)
3. New items (deduped against Neon DB) are sent to the LLM in one call
4. LLM produces structured findings with summary, deep analysis, and "so what"
5. HTML report is generated and emailed to both recipients via Resend
6. You click 👍 or 👎 in the email → hits the Flask server → saved to Neon
7. Next run: feedback history is injected into LLM prompt to improve relevance

---

## Quick Start — Local Development

### 1. Prerequisites
- Python 3.9+
- A Neon account with a database (free at https://neon.tech)

### 2. Install dependencies
```bash
cd research_agent
pip install -r requirements.txt
```

### 3. Set up environment variables
```bash
cp .env.example .env
# Edit .env and fill in all values
```

### 4. Fill in config.yaml
Add your API keys for Gemini/Anthropic, Tavily, and NewsAPI.
Update your email recipients.

### 5. Run locally (one-shot pipeline)
```bash
python main.py
```

### 6. Run with scheduler locally
```bash
python scheduler.py
```
Then open `http://localhost:5001/run?token=your_token` to trigger manually.

---

## Environment Variables

Copy `.env.example` to `.env` and fill in:

| Variable | Description | Where to get it |
|---|---|---|
| `NEON_DATABASE_URL` | Neon PostgreSQL connection string | https://console.neon.tech → Connection string |
| `BREVO_API_KEY` | Brevo API key | https://app.brevo.com → SMTP & API → API Keys |
| `BREVO_SENDER_EMAIL` | Verified sender email in Brevo | https://app.brevo.com → Senders & IP → Senders |
| `BREVO_SENDER_NAME` | Display name for sent emails | Any string, e.g. `Research Agent` (optional) |
| `RENDER_APP_URL` | Your Render app public URL | Set after first Render deploy |
| `RUN_TOKEN` | Secret token for /run endpoint | Make up any random string |

---

## API Keys (in config.yaml)

### Google Gemini — Free, recommended to start
1. Go to https://aistudio.google.com/app/apikey
2. Click **Create API key** — no credit card needed
3. Paste under `api_keys.gemini` in `config.yaml`
4. Ensure `llm.provider: "gemini"` in `config.yaml`

### Anthropic Claude — Paid, higher accuracy
1. Go to https://console.anthropic.com → API Keys → Create Key
2. Paste under `api_keys.anthropic` in `config.yaml`
3. Set `llm.provider: "claude"` in `config.yaml`

**Switching providers:** Change one line — `llm.provider: "gemini"` or `"claude"`.

### Tavily — Free tier
1. Go to https://tavily.com → sign up
2. Copy API key → `api_keys.tavily` in `config.yaml`
3. Free tier: 1,000 searches/month

### NewsAPI — Free tier
1. Go to https://newsapi.org → Get API Key
2. Paste under `api_keys.newsapi` in `config.yaml`
3. Free tier: 100 req/day, localhost only (fine for local testing)

### Reddit — Pending approval
Reddit API registration is pending. The agent currently uses
`reddit_via_tavily_collector.py` which searches `site:reddit.com` via Tavily.
When Reddit API is approved:
1. Fill in `reddit_client_id`, `reddit_client_secret`, `reddit_user_agent` in `config.yaml`
2. In `main.py`, replace `RedditViaTavilyCollector` import with `RedditCollector`

---

## Email Setup (Brevo)

[Brevo](https://brevo.com) (formerly Sendinblue) sends via plain HTTPS (port 443),
so it is never blocked by Render. Free tier: **300 emails/day, 9,000/month**.
No custom domain needed — you only verify your sender *email address* once.
You can immediately send to any recipient (your wife's Gmail, etc.).

### One-time setup

1. Sign up free at **https://app.brevo.com** (no credit card)
2. Go to your name (top-right) → **SMTP & API** → **API Keys** → **Generate a new API key**
   → copy it to `BREVO_API_KEY` in your env vars
3. Go to **Senders & IP** → **Senders** → **Add a Sender**
   → enter any email you own (e.g. your Gmail) → click the verification link Brevo sends you
   → copy that email address to `BREVO_SENDER_EMAIL` in your env vars
4. Update `email.recipients` in `config.yaml` with both Gmail addresses

**Note:** Emails arrive from whatever sender address you verified in step 3.
No spam issues — recipients don't need to do anything.

---

## Deploying to Render

### First deploy
1. Push your code to a GitHub repository
   - Make sure `.env` and `config.yaml` are in `.gitignore` (they are)
   - Commit `config.yaml.example` and `.env.example` instead
2. Go to https://render.com → New → Web Service
3. Connect your GitHub repo
4. Render will detect `render.yaml` and auto-configure the service
5. Go to **Environment** tab → add all environment variables:
   - `NEON_DATABASE_URL`
   - `BREVO_API_KEY`
   - `BREVO_SENDER_EMAIL` → the email you verified in Brevo
   - `BREVO_SENDER_NAME` → e.g. `Research Agent` (optional)
   - `RENDER_APP_URL` → set to `https://your-service-name.onrender.com`
   - `RUN_TOKEN` → any secret string you choose
6. Also add your data source API keys as env vars OR keep them in `config.yaml`
   (config.yaml is included in the deploy since it has no secrets)
7. Deploy

### After deploy
- Your app URL: `https://your-service-name.onrender.com`
- Manual trigger: `https://your-service-name.onrender.com/run?token=YOUR_TOKEN`
- Health check: `https://your-service-name.onrender.com/health`

### Keep the service awake (UptimeRobot)
Render free tier sleeps after 15 minutes of inactivity. If the service is asleep
at 7am IST, the scheduled job will be missed.

Fix: Set up a free ping with UptimeRobot.
1. Go to https://uptimerobot.com → sign up free
2. Add Monitor → HTTP(s) → URL: `https://your-app.onrender.com/health`
3. Set interval: every 5 minutes
4. Done — your service stays awake permanently

---

## Manual Trigger

To run the pipeline immediately without waiting for 7am:
```
GET https://your-app.onrender.com/run?token=YOUR_RUN_TOKEN
```

Open this URL in your browser. The pipeline starts in the background and you
receive an email when it completes (usually 2–4 minutes). The browser shows
a confirmation page immediately.

---

## Switching LLM Providers

One line change in `config.yaml`:
```yaml
llm:
  provider: "gemini"    # change to "claude" for higher accuracy
```

| Provider | Model | Cost | Notes |
|---|---|---|---|
| `gemini` | gemini-2.0-flash | Free | Good quality, occasional JSON formatting issues |
| `claude` | claude-opus-4-6 | ~$0.20/run | Best accuracy, most reliable JSON output |

---

## Customising Your Research

### Business context
Edit `business_context` in `config.yaml`. This is injected into every LLM call.
The more specific you are, the better the findings. Update it as your thinking evolves.

### Base topics
Edit `base_topics` in `config.yaml`. Searched on every run.

### Extra topics (one-off)
```bash
python main.py --topics "water purification SME India" "agri drone rural"
```

### Adjusting LLM behaviour
- `llm.temperature`: 0.1–0.3 = focused/consistent. 0.5–0.7 = more exploratory.
- `llm.gemini_model`: Try `gemini-1.5-pro` for better quality (still free, slower).
- `llm.claude_model`: Use `claude-haiku-4-5-20251001` for faster/cheaper Claude runs.

---

## Troubleshooting

### Scheduled job not running on Render
The Render free web service sleeps after 15 minutes of no traffic. Set up UptimeRobot
to ping `/health` every 5 minutes — see the Keep Awake section above.

### Gemini quota errors (429)
If you see `limit: 0` in the error, your Google project may have no free quota.
Create a fresh project at https://console.cloud.google.com, then get a new API key
at https://aistudio.google.com/app/apikey linked to that new project.

### Emails not arriving
1. Check both email addresses are verified in your Resend dashboard
2. Check spam/junk folder — emails from `onboarding@resend.dev` may land there initially
3. Check Resend dashboard → Logs for delivery status

### Database connection errors
Ensure `NEON_DATABASE_URL` includes `?sslmode=require` at the end.
Neon requires SSL. Format: `postgresql://user:pass@host/db?sslmode=require`

### Feedback links not working
Ensure `RENDER_APP_URL` is set correctly in your environment (no trailing slash).
Locally, set it to `http://localhost:5001` in your `.env`.

---

## Estimated Costs

| Service | Usage | Cost |
|---|---|---|
| Render Web Service | Always-on Flask + scheduler | Free |
| Neon PostgreSQL | Persistent DB | Free |
| Brevo | 2 emails/day (300/day limit) | Free |
| Gemini 2.0 Flash | ~10,000 tokens/run | Free |
| Claude Opus | ~10,000 tokens/run | ~$0.20/run |
| Tavily | ~30 searches/run | Free (1,000/month) |
| NewsAPI | ~20 requests/run | Free (100/day) |
| UptimeRobot | Ping every 5 min | Free |

**Total with Gemini: $0/month. Total with Claude: ~$6/month.**

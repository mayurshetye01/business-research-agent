# DEPLOYMENT.md
# Deploying the Business Research Agent to Render

This guide sets up:
- **Neon** — free PostgreSQL database (replaces SQLite on the cloud)
- **Twilio SendGrid** — free email delivery (100 emails/day)
- **Render** — two free services: a daily cron job + a feedback web service

Time required: ~30 minutes.

---

## Prerequisites

- The project pushed to a **GitHub repository** (public or private)
- Accounts created at:
  - [render.com](https://render.com) (free)
  - [neon.tech](https://neon.tech) (free)
  - [sendgrid.com](https://sendgrid.com) (free)
- All your API keys ready (`GEMINI_API_KEY`, `TAVILY_API_KEY`, `REDDIT_*`, `NEWSAPI_KEY`)

---

## Part 1 — Database (Neon PostgreSQL)

Render's filesystem is ephemeral — `agent_memory.db` would be wiped on every restart.
Neon provides a free, permanent PostgreSQL database.

1. Go to [neon.tech](https://neon.tech) → **Sign up** → **New Project**
2. Name it `research-agent`, pick the region closest to you → **Create Project**
3. On the project dashboard, click **Connection Details**
4. Select **Connection string** → copy the full string. It looks like:
   ```
   postgresql://user:password@ep-xxx.us-east-1.aws.neon.tech/neondb?sslmode=require
   ```
5. Save this string — you will add it to Render as `DATABASE_URL`.

> The schema (tables) is created automatically on first run via `store.init_db()`.

---

## Part 2 — Email (Twilio SendGrid)

1. Go to [sendgrid.com](https://sendgrid.com) → **Start for Free** → create account
2. **Verify a sender identity:**
   - In the dashboard go to **Settings → Sender Authentication**
   - Click **Verify a Single Sender** → fill in your email address → **Create**
   - Check your inbox and click the verification link
3. **Create an API key:**
   - Go to **Settings → API Keys** → **Create API Key**
   - Name it `research-agent`, permission: **Restricted Access → Mail Send → Full Access**
   - Click **Create & View** → copy the key (shown only once)
4. Save the key as `SENDGRID_API_KEY` and your verified email as `EMAIL_FROM`.

---

## Part 3 — Deploy to Render

### Step 3.1 — Push code to GitHub

Make sure all new files are committed and pushed:

```bash
git add .
git commit -m "feat: add email, cloud deployment, PostgreSQL support"
git push
```

Verify your `.gitignore` still excludes `config.yaml`, `agent_memory.db`, `report.html`.

---

### Step 3.2 — Deploy the Feedback Web Service

1. Go to [render.com](https://render.com) → **New** → **Web Service**
2. Connect your GitHub account → select your repository → **Connect**
3. Fill in the settings:
   | Field | Value |
   |---|---|
   | Name | `research-agent-api` |
   | Environment | `Python 3` |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `gunicorn app:app --workers 2 --bind 0.0.0.0:$PORT --timeout 60` |
   | Instance Type | **Free** |
4. Click **Advanced** → **Add Environment Variable** — add all variables from the table below (web service column)
5. Click **Create Web Service**
6. Wait for the first deploy to finish (~2 min). Note the service URL shown at the top (e.g. `https://research-agent-api.onrender.com`) — you need this for `FEEDBACK_BASE_URL`.

---

### Step 3.3 — Deploy the Cron Job

1. Go to **New** → **Cron Job**
2. Connect the same repository
3. Fill in the settings:
   | Field | Value |
   |---|---|
   | Name | `research-agent-cron` |
   | Environment | `Python 3` |
   | Build Command | `pip install -r requirements.txt` |
   | Command | `python main.py` |
   | Schedule | `30 1 * * *` (= 7:00 AM IST) |
4. Add the same environment variables (cron job column in the table below)
5. Click **Create Cron Job**

---

### Step 3.4 — Environment Variables

Set these in **both** the Web Service and the Cron Job dashboards under **Environment**:

| Variable | Value | Notes |
|---|---|---|
| `DATABASE_URL` | your Neon connection string | From Part 1 |
| `FEEDBACK_BASE_URL` | `https://research-agent-api.onrender.com` | Web service URL from Step 3.2 |
| `GEMINI_API_KEY` | your key | Or leave empty if using Claude |
| `ANTHROPIC_API_KEY` | your key | Or leave empty if using Gemini |
| `TAVILY_API_KEY` | your key | Required |
| `REDDIT_CLIENT_ID` | your key | Required |
| `REDDIT_CLIENT_SECRET` | your key | Required |
| `REDDIT_USER_AGENT` | `research_agent/1.0 by u/YOUR_USERNAME` | Required |
| `NEWSAPI_KEY` | your key | Required |
| `SENDGRID_API_KEY` | your key | From Part 2 |
| `EMAIL_FROM` | `you@example.com` | Must match verified SendGrid sender |
| `EMAIL_RECIPIENTS` | `you@gmail.com,wife@gmail.com` | Comma-separated |
| `BUSINESS_CONTEXT` | your full business context text | Paste the multi-line text directly |
| `BASE_TOPICS` | `EV battery India,solar monitoring India,Goa business` | Comma-separated |
| `LLM_PROVIDER` | `gemini` | Or `claude` |
| `GEMINI_MODEL` | `gemini-2.0-flash` | Or any Gemini model name |

> **Tip:** `BUSINESS_CONTEXT` is multi-line. Render's dashboard supports multi-line env var values — just paste the text directly into the value field.

---

## Part 4 — Verify the Deployment

### Test the feedback web service

Open in a browser:
```
https://research-agent-api.onrender.com/health
```
You should see `OK`. *(First load may take 30–60 seconds if the service is sleeping.)*

### Trigger the cron job manually

1. In Render dashboard → **research-agent-cron** → **Trigger Run**
2. Watch the logs — you should see the 6-step pipeline run and an email sent
3. Check your inbox for the report email with findings and 👍/👎 links
4. Click a feedback link — you should see the "Feedback Saved" confirmation page

### Verify feedback is saved

After clicking a feedback link, trigger the cron job again and check the logs:
```
Loaded X liked and Y disliked items from history
```
The count should reflect your click.

---

## Scheduled Run Time

The cron schedule `30 1 * * *` runs at **01:30 UTC = 07:00 AM IST**.

To change the time, edit `render.yaml` and redeploy, or update the schedule directly in the Render dashboard. Use [crontab.guru](https://crontab.guru) to build the expression.

| Desired IST time | UTC cron expression |
|---|---|
| 7:00 AM | `30 1 * * *` |
| 8:00 AM | `30 2 * * *` |
| 6:00 AM | `30 0 * * *` |

---

## Local Development (unchanged)

Local dev continues to work exactly as before:

```bash
# Run with config.yaml + SQLite (no cloud services needed)
python main.py --no-email

# Run with email disabled
python main.py --no-email

# Start local feedback server
python app.py         # replaces feedback_server/server.py
# or still use the old one:
python feedback_server/server.py
```

Set `feedback_base_url: ""` in `config.yaml` to suppress feedback links in local emails.

---

## Troubleshooting

**Cron job fails with `ModuleNotFoundError`**
→ Check that `requirements.txt` includes all new packages and the build step ran successfully.

**`DATABASE_URL` connection errors**
→ Ensure the Neon connection string includes `?sslmode=require` at the end. Neon requires SSL.

**Email not received**
→ Check SendGrid Activity Feed (dashboard → Activity) for delivery status. Verify `EMAIL_FROM` matches a verified sender. Check spam folder.

**Feedback link shows cold-start delay**
→ Render free web services sleep after 15 min of inactivity. The first feedback click after a long gap may take 30–60 seconds. This is normal. Upgrade to a $7/month paid instance for instant response.

**`BUSINESS_CONTEXT` truncated**
→ Render env vars support up to 32 KB. If your context is longer, shorten it or split into multiple paragraphs.

**"No new findings today" every run**
→ Reduce `DEDUP_WINDOW_DAYS` (default: 30) by adding env var `DEDUP_WINDOW_DAYS=7`, or add more specific topics via `BASE_TOPICS`.


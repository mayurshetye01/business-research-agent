"""
Scheduler — Entry point for Render deployment.
Starts two things in the same process:
  1. APScheduler: fires run_pipeline() daily at 7:00 AM IST (01:30 UTC)
  2. Flask web server: serves /feedback, /run, /health endpoints

Run locally:   python scheduler.py
Run on Render: configured via Procfile → web: python scheduler.py

Environment variables required (set in .env locally, Render dashboard in prod):
  NEON_DATABASE_URL   — Neon PostgreSQL connection string
  RESEND_API_KEY      — Resend email API key
  RENDER_APP_URL      — Your Render app URL (e.g. https://research-agent.onrender.com)
  RUN_TOKEN           — Secret token for /run endpoint
"""

import logging
import os
import sys

from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)]
)
log = logging.getLogger(__name__)

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz

from main import run_pipeline
from web.app import app, set_pipeline


def scheduled_run():
    """Wrapper called by APScheduler — catches all exceptions so the
    scheduler itself never crashes."""
    log.info("  APScheduler: firing scheduled daily run")
    try:
        run_pipeline()
    except Exception as e:
        log.error(f"  Scheduled pipeline run failed: {e}")


def start_scheduler():
    IST = pytz.timezone("Asia/Kolkata")
    scheduler = BackgroundScheduler(timezone=IST)
    scheduler.add_job(
        func=scheduled_run,
        trigger=CronTrigger(hour=7, minute=0, timezone=IST),
        id="daily_research_run",
        name="Daily research pipeline at 7:00 AM IST",
        replace_existing=True,
    )
    scheduler.start()
    log.info("  APScheduler started — daily run scheduled at 07:00 IST")
    return scheduler


if __name__ == "__main__":
    # Register pipeline with Flask /run endpoint
    set_pipeline(run_pipeline)

    # Start background scheduler
    scheduler = start_scheduler()

    # Start Flask (blocks here)
    port = int(os.environ.get("PORT", 5001))
    log.info(f"  Flask starting on port {port}")
    log.info(f"  Manual trigger: GET http://localhost:{port}/run?token=<your_token>")
    log.info(f"  Health check:   GET http://localhost:{port}/health")

    try:
        app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
    except (KeyboardInterrupt, SystemExit):
        log.info("  Shutting down scheduler...")
        scheduler.shutdown()

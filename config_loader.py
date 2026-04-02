"""
Config Loader — Loads configuration from config.yaml (local dev) or environment
variables (cloud / Render deployment).

When config.yaml is absent (e.g. on Render where it is gitignored), all settings
are read from flat environment variables. See DEPLOYMENT.md for the full variable list.

Usage:
    from config_loader import load_config
    cfg = load_config()           # auto-detects config.yaml vs env vars
    cfg = load_config("my.yaml")  # explicit path
"""

import json
import logging
import os

import yaml

log = logging.getLogger(__name__)


def load_config(path: str = "config.yaml") -> dict:
    """Load config from YAML file if present, else fall back to environment variables."""
    if os.path.exists(path):
        with open(path, "r") as f:
            cfg = yaml.safe_load(f)
        log.info(f"  Config loaded from {path}")
        return cfg
    log.info(f"  {path} not found — loading config from environment variables")
    return _from_env()


def _from_env() -> dict:
    """Build the full config dict from environment variables (used in cloud deployment)."""

    # EMAIL_RECIPIENTS — comma-separated string → list
    recipients_raw = os.environ.get("EMAIL_RECIPIENTS", "")
    recipients = [r.strip() for r in recipients_raw.split(",") if r.strip()]

    # BASE_TOPICS — comma-separated string or JSON array
    base_topics_raw = os.environ.get("BASE_TOPICS", "")
    if base_topics_raw.strip().startswith("["):
        try:
            base_topics = json.loads(base_topics_raw)
        except json.JSONDecodeError:
            base_topics = []
    else:
        base_topics = [t.strip() for t in base_topics_raw.split(",") if t.strip()]

    # REDDIT_SUBREDDITS — comma-separated string
    subreddits_raw = os.environ.get(
        "REDDIT_SUBREDDITS",
        "india,IndiaInvestments,indianbusiness,StartUpIndia,solar,EVIndia,bangalore,entrepreneur",
    )
    subreddits = [s.strip() for s in subreddits_raw.split(",") if s.strip()]

    return {
        "api_keys": {
            "gemini":               os.environ.get("GEMINI_API_KEY", ""),
            "anthropic":            os.environ.get("ANTHROPIC_API_KEY", ""),
            "tavily":               os.environ.get("TAVILY_API_KEY", ""),
            "reddit_client_id":     os.environ.get("REDDIT_CLIENT_ID", ""),
            "reddit_client_secret": os.environ.get("REDDIT_CLIENT_SECRET", ""),
            "reddit_user_agent":    os.environ.get("REDDIT_USER_AGENT", "research_agent/1.0"),
            "newsapi":              os.environ.get("NEWSAPI_KEY", ""),
        },
        "business_context":  os.environ.get("BUSINESS_CONTEXT", ""),
        "base_topics":       base_topics,
        # URL of the deployed feedback web service — used to build feedback links in emails
        "feedback_base_url": os.environ.get("FEEDBACK_BASE_URL", ""),
        "reddit": {
            "subreddits":          subreddits,
            "posts_per_subreddit": int(os.environ.get("REDDIT_POSTS_PER_SUB", "25")),
            "min_score":           int(os.environ.get("REDDIT_MIN_SCORE", "5")),
        },
        "news": {
            "country":            os.environ.get("NEWS_COUNTRY", "in"),
            "language":           os.environ.get("NEWS_LANGUAGE", "en"),
            "articles_per_topic": int(os.environ.get("NEWS_ARTICLES_PER_TOPIC", "5")),
        },
        "tavily": {
            "results_per_query": int(os.environ.get("TAVILY_RESULTS_PER_QUERY", "5")),
            "search_depth":      os.environ.get("TAVILY_SEARCH_DEPTH", "advanced"),
            "exclude_domains":   ["wikipedia.org"],
        },
        "llm": {
            "provider":     os.environ.get("LLM_PROVIDER", "gemini"),
            "gemini_model": os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"),
            "claude_model": os.environ.get("CLAUDE_MODEL", "claude-opus-4-6"),
            "max_tokens":   int(os.environ.get("LLM_MAX_TOKENS", "4000")),
            "temperature":  float(os.environ.get("LLM_TEMPERATURE", "0.3")),
        },
        "report": {
            # On Render (no persistent disk) write to /tmp — fine, it just needs
            # to exist long enough to be attached to the email in the same process.
            "output_file":             os.environ.get("REPORT_OUTPUT_FILE", "/tmp/report.html"),
            "max_findings_in_summary": int(os.environ.get("REPORT_MAX_SUMMARY", "5")),
            "title":                   os.environ.get("REPORT_TITLE", "Business Research Report"),
        },
        "memory": {
            "db_file":              os.environ.get("DB_FILE", "agent_memory.db"),
            "dedup_window_days":    int(os.environ.get("DEDUP_WINDOW_DAYS", "30")),
            "max_feedback_context": int(os.environ.get("MAX_FEEDBACK_CONTEXT", "20")),
        },
        "email": {
            "sendgrid_api_key":      os.environ.get("SENDGRID_API_KEY", ""),
            "from_address":          os.environ.get("EMAIL_FROM", ""),
            "from_name":             os.environ.get("EMAIL_FROM_NAME", "Business Research Agent"),
            "recipients":            recipients,
            "subject_prefix":        os.environ.get("EMAIL_SUBJECT_PREFIX", "Business Research Report"),
            "max_findings_in_email": int(os.environ.get("EMAIL_MAX_FINDINGS", "5")),
        },
    }


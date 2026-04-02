"""
Research Agent — Core Pipeline
Collects data, analyses with LLM, builds report, sends email.

This module exposes run_pipeline() which is called by:
  - scheduler.py  (daily schedule at 7am IST + manual /run endpoint)
  - CLI:  python main.py  (local testing)

CLI usage:
    python main.py
    python main.py --topics "solid state battery India" "agri cold storage"
    python main.py --skip-reddit --skip-news
"""

import argparse
import logging
import sys
import os
from datetime import datetime
from typing import List

import yaml
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)]
)
log = logging.getLogger(__name__)

_cfg = None


def load_config(path: str = "config.yaml") -> dict:
    global _cfg
    if _cfg is None:
        with open(path, "r") as f:
            _cfg = yaml.safe_load(f)
        # Override API keys from environment variables if set
        api_keys = _cfg.get("api_keys", {})
        env_map = {
            "gemini": "GEMINI_API_KEY",
            "anthropic": "ANTHROPIC_API_KEY",
            "tavily": "TAVILY_API_KEY",
            "newsapi": "NEWSAPI_KEY",
        }
        for key, env_var in env_map.items():
            env_val = os.environ.get(env_var)
            if env_val:
                api_keys[key] = env_val
        _cfg["api_keys"] = api_keys
    return _cfg


def run_pipeline(
    extra_topics: List[str] = None,
    skip_reddit: bool = False,
    skip_news: bool = False,
    skip_tavily: bool = False,
):
    """
    Main pipeline. Called by scheduler (daily + manual trigger) and CLI.
    """
    from collectors.reddit_via_tavily_collector import RedditViaTavilyCollector
    from collectors.tavily_collector import TavilyCollector
    from collectors.news_collector import NewsCollector
    from memory.store import MemoryStore
    from analyser.llm import LLMAnalyser
    from report.builder import ReportBuilder
    from mailer.sender import EmailSender

    cfg = load_config()

    log.info("=" * 60)
    log.info("  Research Agent Pipeline Starting")
    log.info(f"  {datetime.now().strftime('%A, %d %B %Y  %H:%M')}")
    log.info("=" * 60)

    all_topics = list(cfg.get("base_topics", []))
    if extra_topics:
        log.info(f"  Extra topics: {extra_topics}")
        all_topics.extend(extra_topics)
    log.info(f"  Total topics: {len(all_topics)}")

    # ── 1. Memory ──────────────────────────────────────────────────────────────
    log.info("\n[1/5] Initialising memory store...")
    store = MemoryStore(cfg)
    store.init_db()
    feedback_context = store.get_feedback_context(
        limit=cfg["memory"]["max_feedback_context"]
    )
    feedback_summary = feedback_context.get("feedback_summary", [])
    total_up = sum(f.get("upvotes", 0) for f in feedback_summary)
    total_down = sum(f.get("downvotes", 0) for f in feedback_summary)
    log.info(f"  {total_up} upvotes / {total_down} downvotes in feedback history")

    # ── 2. Collect ─────────────────────────────────────────────────────────────
    log.info("\n[2/5] Collecting data...")
    raw_items = []

    if not skip_reddit:
        try:
            reddit = RedditViaTavilyCollector(cfg)
            items = reddit.collect(all_topics)
            log.info(f"  Reddit-via-Tavily: {len(items)} items")
            raw_items.extend(items)
        except Exception as e:
            log.warning(f"  Reddit-via-Tavily failed: {e}")
    else:
        log.info("  Reddit: skipped")

    if not skip_tavily:
        try:
            tavily = TavilyCollector(cfg)
            items = tavily.collect(all_topics)
            log.info(f"  Tavily: {len(items)} items")
            raw_items.extend(items)
        except Exception as e:
            log.warning(f"  Tavily failed: {e}")
    else:
        log.info("  Tavily: skipped")

    if not skip_news:
        try:
            news = NewsCollector(cfg)
            items = news.collect(all_topics)
            log.info(f"  News: {len(items)} items")
            raw_items.extend(items)
        except Exception as e:
            log.warning(f"  News failed: {e}")
    else:
        log.info("  News: skipped")

    log.info(f"  Total raw items: {len(raw_items)}")

    # ── 3. Dedup ───────────────────────────────────────────────────────────────
    log.info("\n[3/5] Deduplicating...")
    new_items = store.filter_seen(raw_items, window_days=cfg["memory"]["dedup_window_days"])
    log.info(f"  {len(raw_items) - len(new_items)} duplicates removed — "
             f"{len(new_items)} new items")

    # ── 4. Analyse ─────────────────────────────────────────────────────────────
    log.info("\n[4/5] Running LLM analysis...")
    findings = []
    if new_items:
        analyser = LLMAnalyser(cfg)
        findings = analyser.analyse(new_items, feedback_context)
        log.info(f"  {len(findings)} findings produced")
        if findings:
            store.save_findings(findings)
            log.info("  Findings saved to database")
    else:
        log.info("  No new items to analyse")


    # Upsert users and get user_id mapping
    recipients = cfg.get("email", {}).get("recipients", [])
    email_to_id = store.upsert_users_and_get_ids(recipients)

    log.info("\n[5/5] Building personalized reports and sending emails...")
    builder = ReportBuilder(cfg)
    sender = EmailSender(cfg)
    all_sent = True
    for recipient in recipients:
        user_id = email_to_id.get(recipient)
        if user_id is None:
            log.warning(f"  No user_id found for recipient {recipient}, skipping.")
            all_sent = False
            continue
        # Use a unique output file per recipient
        safe_email = recipient.replace('@', '_at_').replace('.', '_')
        builder.output_file = f"report-{safe_email}.html"
        html_content, output_path = builder.build(findings, all_topics, user_id=user_id)
        log.info(f"  Report for {recipient} written to: {os.path.abspath(output_path)}")
        try:
            # Send only to the current recipient
            sender.recipients = [recipient]
            sent = sender.send_report(html_content, len(findings))
            if sent:
                log.info(f"  Email sent successfully to {recipient}")
            else:
                all_sent = False
        except Exception as e:
            log.warning(f"  Email sending failed for {recipient}: {e}")
            all_sent = False

    log.info("\n" + "=" * 60)
    log.info(f"  Done — {len(findings)} findings. Report: {os.path.abspath(output_path)}")
    log.info("=" * 60 + "\n")


# ── CLI entry point ────────────────────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(description="Run the business research agent.")
    parser.add_argument("--topics", nargs="+", metavar="TOPIC", default=[])
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--skip-reddit", action="store_true")
    parser.add_argument("--skip-news", action="store_true")
    parser.add_argument("--skip-tavily", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_pipeline(
        extra_topics=args.topics,
        skip_reddit=args.skip_reddit,
        skip_news=args.skip_news,
        skip_tavily=args.skip_tavily,
    )

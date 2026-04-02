"""
Research Agent — Main Entry Point
Usage:
    python main.py
    python main.py --topics "solid state battery India" "agri cold storage Goa"
    python main.py --topics "water purification SME" --max-results 10
    python main.py --no-email          # skip email even if SendGrid is configured
"""

import argparse
import logging
import sys
import os
from datetime import datetime

from collectors.reddit_collector import RedditCollector
from collectors.tavily_collector import TavilyCollector
from collectors.news_collector import NewsCollector
from memory.store import MemoryStore
from analyser.llm import LLMAnalyser
from report.builder import ReportBuilder
from config_loader import load_config
from notifier.email_sender import EmailSender

# ── Logging setup ─────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)]
)
log = logging.getLogger(__name__)



def parse_args():
    parser = argparse.ArgumentParser(
        description="Run the business research agent."
    )
    parser.add_argument(
        "--topics",
        nargs="+",
        metavar="TOPIC",
        help='Extra topics to research this run. E.g. --topics "agri drone India" "water ATM rural"',
        default=[]
    )
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to config file (default: config.yaml)"
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=None,
        help="Override max results per source (useful for quick test runs)"
    )
    parser.add_argument(
        "--skip-reddit",
        action="store_true",
        help="Skip Reddit collection (useful if rate-limited)"
    )
    parser.add_argument(
        "--skip-news",
        action="store_true",
        help="Skip News API collection"
    )
    parser.add_argument(
        "--skip-tavily",
        action="store_true",
        help="Skip Tavily web search collection"
    )
    parser.add_argument(
        "--no-email",
        action="store_true",
        help="Skip sending the email report (overrides config even if SendGrid is set)"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    cfg = load_config(args.config)

    log.info("=" * 60)
    log.info("  Research Agent Starting")
    log.info(f"  {datetime.now().strftime('%A, %d %B %Y  %H:%M')}")
    log.info("=" * 60)

    # Combine base topics from config with any extra topics from CLI
    all_topics = list(cfg.get("base_topics", []))
    if args.topics:
        log.info(f"Extra topics from CLI: {args.topics}")
        all_topics.extend(args.topics)
    log.info(f"Total topics to research: {len(all_topics)}")

    # ── Step 1: Initialise memory store ───────────────────────────────────────
    log.info("\n[1/6] Initialising memory store...")
    store = MemoryStore(cfg["memory"]["db_file"])
    store.init_db()
    feedback_context = store.get_feedback_context(
        limit=cfg["memory"]["max_feedback_context"]
    )
    log.info(f"  Loaded {len(feedback_context['liked'])} liked and "
             f"{len(feedback_context['disliked'])} disliked items from history")

    # ── Step 2: Collect raw data ───────────────────────────────────────────────
    log.info("\n[2/6] Collecting data from sources...")
    raw_items = []

    if not args.skip_reddit:
        try:
            reddit = RedditCollector(cfg)
            reddit_items = reddit.collect(all_topics)
            log.info(f"  Reddit:  {len(reddit_items)} items")
            raw_items.extend(reddit_items)
        except Exception as e:
            log.warning(f"  Reddit collection failed: {e}")
    else:
        log.info("  Reddit:  skipped")

    if not args.skip_tavily:
        try:
            tavily = TavilyCollector(cfg)
            tavily_items = tavily.collect(all_topics)
            log.info(f"  Tavily:  {len(tavily_items)} items")
            raw_items.extend(tavily_items)
        except Exception as e:
            log.warning(f"  Tavily collection failed: {e}")
    else:
        log.info("  Tavily:  skipped")

    if not args.skip_news:
        try:
            news = NewsCollector(cfg)
            news_items = news.collect(all_topics)
            log.info(f"  News:    {len(news_items)} items")
            raw_items.extend(news_items)
        except Exception as e:
            log.warning(f"  News collection failed: {e}")
    else:
        log.info("  News:    skipped")

    log.info(f"  Total raw items collected: {len(raw_items)}")

    # ── Step 3: Dedup against memory ──────────────────────────────────────────
    log.info("\n[3/6] Deduplicating against memory...")
    new_items = store.filter_seen(
        raw_items,
        window_days=cfg["memory"]["dedup_window_days"]
    )
    log.info(f"  {len(raw_items) - len(new_items)} duplicates removed — "
             f"{len(new_items)} new items remain")

    # ── Step 4: LLM Analysis ───────────────────────────────────────────────────
    log.info("\n[4/6] Running LLM analysis...")
    if not new_items:
        log.info("  No new items to analyse.")
        findings = []
    else:
        analyser = LLMAnalyser(cfg)
        findings = analyser.analyse(new_items, feedback_context)
        log.info(f"  LLM produced {len(findings)} structured findings")

        # Save findings to memory
        store.save_findings(findings)
        log.info("  Findings saved to memory store")

    # ── Step 5: Build HTML report ──────────────────────────────────────────────
    log.info("\n[5/6] Building HTML report...")
    builder = ReportBuilder(cfg)
    output_path = builder.build(findings, all_topics)
    log.info(f"  Report written to: {os.path.abspath(output_path)}")

    # ── Step 6: Send email report ──────────────────────────────────────────────
    log.info("\n[6/6] Sending email report...")
    if args.no_email:
        log.info("  Email: skipped (--no-email flag set)")
    else:
        sender = EmailSender(cfg)
        sender.send(findings, output_path, all_topics)

    log.info("\n" + "=" * 60)
    if findings:
        log.info(f"  Done — {len(findings)} findings in report.")
    else:
        log.info("  Done — no new findings today.")
    log.info(f"  Open: {os.path.abspath(output_path)}")
    log.info("=" * 60 + "\n")


if __name__ == "__main__":
    main()

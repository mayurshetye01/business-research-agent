"""
Centralized manager for all data sources using config.yaml
"""
import yaml
from pathlib import Path
from typing import List, Dict, Any
from .reddit import fetch_reddit_trends
from .hackernews import fetch_hackernews_top, fetch_hackernews_new, fetch_hackernews_best
from .google_news import fetch_google_news_trends

CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"

def load_config() -> Dict[str, Any]:
    """Load configuration from YAML file."""
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"Config file not found: {CONFIG_PATH}")
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def collect_from_reddit(config: Dict) -> List[str]:
    """Collect trends from Reddit based on config."""
    trends = []
    reddit_config = config.get('reddit', {})

    if not reddit_config.get('enabled', True):
        return trends

    subreddits = reddit_config.get('subreddits', [])
    user_agent = reddit_config.get('user_agent', 'BusinessIdeaBot/0.1')

    for sub in subreddits:
        name = sub.get('name')
        limit = sub.get('limit', 5)
        time_filter = sub.get('time_filter', 'day')

        # Map time_filter to Reddit's parameter
        # Reddit uses: hour, day, week, month, year, all
        valid_filters = ['hour', 'day', 'week', 'month', 'year', 'all']
        if time_filter not in valid_filters:
            time_filter = 'day'

        fetched = fetch_reddit_trends(name, limit, time_filter, user_agent)
        trends.extend(fetched)

    return trends

def collect_from_hackernews(config: Dict) -> List[str]:
    """Collect stories from Hacker News based on config."""
    trends = []
    hn_config = config.get('hackernews', {})

    if not hn_config.get('enabled', True):
        return trends

    story_types = hn_config.get('story_types', [])

    for story_type in story_types:
        type_name = story_type.get('type')
        limit = story_type.get('limit', 5)

        if type_name == 'topstories':
            fetched = fetch_hackernews_top(limit)
        elif type_name == 'newstories':
            fetched = fetch_hackernews_new(limit)
        elif type_name == 'beststories':
            fetched = fetch_hackernews_best(limit)
        else:
            print(f"Warning: Unknown Hacker News story type: {type_name}")
            continue

        trends.extend(fetched)

    return trends

def collect_from_google_news(config: Dict) -> List[str]:
    """Collect news from Google News based on config."""
    trends = []
    gn_config = config.get('google_news', {})

    if not gn_config.get('enabled', True):
        return trends

    queries = gn_config.get('queries', [])

    for q in queries:
        query = q.get('query')
        limit = q.get('limit', 5)
        language = q.get('language', 'en')
        country = q.get('country', 'US')

        fetched = fetch_google_news_trends(query, limit, language, country)
        trends.extend(fetched)

    return trends

def collect_all_trends() -> List[str]:
    """
    Collect trends from all enabled sources defined in config.yaml.
    Returns a combined list of trend strings.
    """
    config = load_config()
    all_trends = []

    print("📡 Collecting trends from configured sources...")

    # Reddit
    reddit_trends = collect_from_reddit(config)
    if reddit_trends:
        print(f"  ✓ Reddit: {len(reddit_trends)} items")
        all_trends.extend(reddit_trends)
    else:
        print("  ⚠ Reddit: No items (disabled or failed)")

    # Hacker News
    hn_trends = collect_from_hackernews(config)
    if hn_trends:
        print(f"  ✓ Hacker News: {len(hn_trends)} items")
        all_trends.extend(hn_trends)
    else:
        print("  ⚠ Hacker News: No items (disabled or failed)")

    # Google News
    gn_trends = collect_from_google_news(config)
    if gn_trends:
        print(f"  ✓ Google News: {len(gn_trends)} items")
        all_trends.extend(gn_trends)
    else:
        print("  ⚠ Google News: No items (disabled or failed)")

    print(f"✅ Total collected: {len(all_trends)} trend items")
    return all_trends
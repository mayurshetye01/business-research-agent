"""
Reddit-via-Tavily Collector — Searches Reddit content via Tavily web search.
This is a drop-in replacement for reddit_collector.py while Reddit API
approval is pending.

Strategy: Use Tavily with site:reddit.com queries to find relevant Reddit
threads. Returns the same dict schema as the original RedditCollector so
nothing else in the codebase needs to change.

When Reddit API approval arrives, swap this out for reddit_collector.py
and update the import in main.py.
"""

import logging
from typing import List, Dict

from tavily import TavilyClient

log = logging.getLogger(__name__)

# Reddit-targeted search queries — focused on complaints and unmet needs
REDDIT_DISCOVERY_QUERIES = [
    "site:reddit.com india EV problem complaint 2025/2026",
    "site:reddit.com india solar energy problem SME 2025/2026",
    "site:reddit.com r/indianbusiness opportunity gap 2025/2026",
    "site:reddit.com r/india small business problem unmet need 2025/2026",
    "site:reddit.com r/IndiaInvestments manufacturing opportunity 2025/2026",
    "site:reddit.com r/StartUpIndia idea gap rural india 2025/2026",
    "site:reddit.com india rural infrastructure complaint 2025/2026",
    "site:reddit.com india energy storage problem 2025/2026",
]


class RedditViaTavilyCollector:

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.client = TavilyClient(api_key=cfg["api_keys"]["tavily"])
        self.results_per_query = cfg["tavily"].get("results_per_query", 5)
        self.search_depth = cfg["tavily"].get("search_depth", "advanced")

    def collect(self, topics: List[str]) -> List[Dict]:
        """
        Runs fixed Reddit-targeted discovery queries plus topic-specific
        site:reddit.com searches for any extra topics passed in.
        """
        all_queries = list(REDDIT_DISCOVERY_QUERIES)

        # Add topic-specific Reddit queries for user-supplied topics
        for topic in topics[:4]:
            all_queries.append(f"site:reddit.com {topic}")

        items = []
        seen_urls = set()

        for query in all_queries:
            try:
                response = self.client.search(
                    query=query,
                    search_depth=self.search_depth,
                    max_results=self.results_per_query,
                )
                for result in response.get("results", []):
                    url = result.get("url", "")
                    if url in seen_urls:
                        continue
                    # Only keep actual Reddit URLs
                    if "reddit.com" not in url:
                        continue
                    seen_urls.add(url)
                    items.append({
                        "source": "reddit/via-tavily",
                        "title": result.get("title", ""),
                        "content": result.get("content", "")[:1500],
                        "url": url,
                        "query": query,
                        "score": result.get("score", 0),
                    })
            except Exception as e:
                log.warning(f"  Reddit-via-Tavily search failed for '{query}': {e}")

        log.info(f"  Reddit-via-Tavily: {len(items)} items collected")
        return items

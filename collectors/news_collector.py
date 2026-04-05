"""
News Collector — Uses NewsAPI to fetch India-focused business and technology news.
"""

import logging
from typing import List, Dict
from datetime import datetime, timedelta

import requests

log = logging.getLogger(__name__)

NEWSAPI_BASE = "https://newsapi.org/v2"


class NewsCollector:

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.api_key = cfg["api_keys"]["newsapi"]
        self.articles_per_topic = cfg["news"].get("articles_per_topic", 5)
        self.language = cfg["news"].get("language", "en")
        # Date range: last 3 days
        self.from_date = (datetime.utcnow() - timedelta(days=3)).strftime("%Y-%m-%d")

    def collect(self, topics: List[str]) -> List[Dict]:
        items = []
        seen_urls = set()

        # Fixed India business queries
        india_queries = [
            "India EV opportunity 2025/2026",
            "India solar energy opportunity 2025/2026",
            "India SME manufacturing 2025/2026",
            "India startup opportunity rural 2025/2026",
            "Goa business investment 2025/2026",
        ]

        # Combine with user topics (first 5 to stay within rate limits)
        all_queries = india_queries + [t for t in topics[:5]]

        for query in all_queries:
            try:
                resp = requests.get(
                    f"{NEWSAPI_BASE}/everything",
                    params={
                        "q": query,
                        "language": self.language,
                        "sortBy": "publishedAt",
                        "from": self.from_date,
                        "pageSize": self.articles_per_topic,
                        "apiKey": self.api_key,
                    },
                    timeout=10,
                )
                resp.raise_for_status()
                data = resp.json()

                for article in data.get("articles", []):
                    url = article.get("url", "")
                    if not url or url in seen_urls:
                        continue
                    if "[Removed]" in (article.get("title") or ""):
                        continue
                    seen_urls.add(url)

                    content = " ".join(filter(None, [
                        article.get("description", ""),
                        article.get("content", "")
                    ]))[:1500]

                    items.append({
                        "source": f"newsapi/{article.get('source', {}).get('name', 'unknown')}",
                        "title": article.get("title", ""),
                        "content": content,
                        "url": url,
                        "published_at": article.get("publishedAt", ""),
                        "query": query,
                    })

            except requests.HTTPError as e:
                log.warning(f"  NewsAPI HTTP error for '{query}': {e}")
            except Exception as e:
                log.warning(f"  NewsAPI failed for '{query}': {e}")

        log.info(f"  News: {len(items)} articles collected")
        return items

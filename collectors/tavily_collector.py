"""
Tavily Collector — Web search covering news, LinkedIn public posts,
blogs, and government portals.
"""

import logging
from typing import List, Dict

from tavily import TavilyClient

log = logging.getLogger(__name__)


class TavilyCollector:

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.client = TavilyClient(api_key=cfg["api_keys"]["tavily"])
        self.results_per_query = cfg["tavily"].get("results_per_query", 5)
        self.search_depth = cfg["tavily"].get("search_depth", "advanced")
        self.exclude_domains = cfg["tavily"].get("exclude_domains", [])

    def collect(self, topics: List[str]) -> List[Dict]:
        """
        Run a Tavily search for each topic.
        Also runs a set of fixed discovery queries aimed at finding
        unmet needs and new opportunities.
        """
        all_queries = list(topics)

        # Fixed discovery queries — focused on finding pain points and opportunities
        discovery_queries = [
            "India small business problem unmet need 2025/2026",
            "India manufacturing opportunity SME 2025/2026",
            "India EV startup opportunity 2025/2026",
            "India solar energy problem complaint 2025/2026",
            "rural India infrastructure gap opportunity 2025/2026",
            "LinkedIn India entrepreneur problem 2025/2026",
        ]
        all_queries.extend(discovery_queries)

        items = []
        seen_urls = set()

        for query in all_queries:
            try:
                response = self.client.search(
                    query=query,
                    search_depth=self.search_depth,
                    max_results=self.results_per_query,
                    exclude_domains=self.exclude_domains,
                    include_answer=True,
                )

                for result in response.get("results", []):
                    url = result.get("url", "")
                    if url in seen_urls:
                        continue
                    seen_urls.add(url)
                    items.append({
                        "source": "tavily/web",
                        "title": result.get("title", ""),
                        "content": result.get("content", "")[:1500],
                        "url": url,
                        "query": query,
                        "score": result.get("score", 0),
                    })

                # Also capture Tavily's synthesised answer if present
                answer = response.get("answer")
                if answer:
                    items.append({
                        "source": "tavily/synthesis",
                        "title": f"Web synthesis: {query}",
                        "content": answer[:1500],
                        "url": "",
                        "query": query,
                        "score": 1.0,
                    })

            except Exception as e:
                log.warning(f"  Tavily search failed for '{query}': {e}")

        log.info(f"  Tavily: {len(items)} items collected")
        return items

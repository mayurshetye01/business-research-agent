"""
Reddit Collector — Uses PRAW to fetch posts from relevant subreddits.
Looks for complaints, unmet needs, and discussions relevant to our topics.
"""

import logging
from typing import List, Dict

import praw

log = logging.getLogger(__name__)


class RedditCollector:

    def __init__(self, cfg: dict):
        self.cfg = cfg
        keys = cfg["api_keys"]
        self.reddit = praw.Reddit(
            client_id=keys["reddit_client_id"],
            client_secret=keys["reddit_client_secret"],
            user_agent=keys["reddit_user_agent"]
        )
        self.subreddits = cfg["reddit"]["subreddits"]
        self.posts_per_sub = cfg["reddit"].get("posts_per_subreddit", 25)
        self.min_score = cfg["reddit"].get("min_score", 5)

    def collect(self, topics: List[str]) -> List[Dict]:
        """
        Two strategies:
        1. Browse hot/new posts in each configured subreddit
        2. Search within subreddits using topic keywords
        """
        items = []

        # Strategy 1: Hot posts from each subreddit
        for sub_name in self.subreddits:
            try:
                subreddit = self.reddit.subreddit(sub_name)
                for post in subreddit.hot(limit=self.posts_per_sub):
                    if post.score < self.min_score:
                        continue
                    if post.is_self and not post.selftext:
                        continue
                    items.append(self._post_to_item(post, sub_name))
            except Exception as e:
                log.warning(f"  Failed to fetch r/{sub_name}: {e}")

        # Strategy 2: Search by topic keywords (uses first 3 topics to avoid rate limits)
        search_topics = topics[:3]
        for topic in search_topics:
            for sub_name in self.subreddits[:4]:  # limit subreddits for search
                try:
                    subreddit = self.reddit.subreddit(sub_name)
                    for post in subreddit.search(topic, sort="relevance", limit=10):
                        if post.score < self.min_score:
                            continue
                        items.append(self._post_to_item(post, sub_name))
                except Exception as e:
                    log.warning(f"  Reddit search failed r/{sub_name} '{topic}': {e}")

        # Deduplicate by post ID within this batch
        seen = set()
        unique = []
        for item in items:
            if item["url"] not in seen:
                seen.add(item["url"])
                unique.append(item)

        log.info(f"  Reddit: {len(unique)} unique posts collected")
        return unique

    @staticmethod
    def _post_to_item(post, subreddit: str) -> Dict:
        content = post.selftext if post.is_self else post.url
        top_comments = []
        try:
            post.comments.replace_more(limit=0)
            for comment in list(post.comments)[:3]:
                if hasattr(comment, "body") and len(comment.body) > 20:
                    top_comments.append(comment.body[:300])
        except Exception:
            pass

        return {
            "source": f"reddit/r/{subreddit}",
            "title": post.title,
            "content": f"{content[:1000]}\n\nTop comments:\n" + "\n---\n".join(top_comments),
            "url": f"https://reddit.com{post.permalink}",
            "score": post.score,
            "num_comments": post.num_comments,
            "subreddit": subreddit,
        }

import requests
from typing import List

def fetch_reddit_trends(subreddit: str, limit: int = 5, time_filter: str = 'day', user_agent: str = 'BusinessIdeaBot/0.1') -> List[str]:
    """
    Fetch top posts from a specific subreddit.

    Args:
        subreddit: Name of the subreddit
        limit: Number of posts to fetch
        time_filter: 'hour', 'day', 'week', 'month', 'year', 'all'
        user_agent: User agent string for the request

    Returns:
        List of trend strings
    """
    trends = []
    url = f"https://www.reddit.com/r/{subreddit}/top.json?limit={limit}&t={time_filter}"
    headers = {"User-Agent": user_agent}

    try:
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        for child in data["data"]["children"]:
            title = child["data"]["title"]
            score = child["data"]["score"]
            trends.append(f"[Reddit r/{subreddit}] {title} (↑{score})")
    except Exception as e:
        print(f"Warning: Could not fetch r/{subreddit}: {e}")

    return trends
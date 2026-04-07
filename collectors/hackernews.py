import requests
from typing import List

def fetch_hackernews_stories(story_type: str = 'topstories', limit: int = 5) -> List[str]:
    """
    Fetch stories from Hacker News.

    Args:
        story_type: 'topstories', 'newstories', or 'beststories'
        limit: Number of stories to fetch

    Returns:
        List of story strings
    """
    stories = []
    try:
        # Map story type to API endpoint
        if story_type == 'topstories':
            url = "https://hacker-news.firebaseio.com/v0/topstories.json"
        elif story_type == 'newstories':
            url = "https://hacker-news.firebaseio.com/v0/newstories.json"
        elif story_type == 'beststories':
            url = "https://hacker-news.firebaseio.com/v0/beststories.json"
        else:
            raise ValueError(f"Unknown story type: {story_type}")

        story_ids = requests.get(url, timeout=10).json()[:limit]

        for sid in story_ids:
            item_url = f"https://hacker-news.firebaseio.com/v0/item/{sid}.json"
            item = requests.get(item_url, timeout=10).json()
            if title := item.get("title"):
                stories.append(f"[Hacker News {story_type}] {title}")
    except Exception as e:
        print(f"Warning: Hacker News ({story_type}) failed: {e}")

    return stories

def fetch_hackernews_top(limit: int = 5) -> List[str]:
    """Convenience function for top stories."""
    return fetch_hackernews_stories('topstories', limit)

def fetch_hackernews_new(limit: int = 5) -> List[str]:
    """Convenience function for new stories."""
    return fetch_hackernews_stories('newstories', limit)

def fetch_hackernews_best(limit: int = 5) -> List[str]:
    """Convenience function for best stories."""
    return fetch_hackernews_stories('beststories', limit)
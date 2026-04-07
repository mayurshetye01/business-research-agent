import requests
import re
from typing import List

def fetch_google_news_trends(query: str, limit: int = 5, language: str = 'en', country: str = 'US') -> List[str]:
    """
    Fetch Google News RSS feed and extract headlines.

    Args:
        query: Search query (use + for spaces)
        limit: Number of headlines to fetch
        language: Language code (en, fr, de, etc.)
        country: Country code (US, UK, etc.)

    Returns:
        List of headline strings
    """
    # Google News RSS URL format
    rss_url = f"https://news.google.com/rss/search?q={query}&hl={language}-{country}&gl={country}&ceid={country}:{language}"
    headlines = []

    try:
        resp = requests.get(rss_url, timeout=10)
        resp.raise_for_status()
        titles = re.findall(r'<title>(.*?)</title>', resp.text)

        # First title is feed title, skip it
        for title in titles[1:limit+1]:
            if title and "Google News" not in title:
                # Clean up HTML entities
                title = title.replace('&#39;', "'").replace('&amp;', '&').replace('&quot;', '"')
                headlines.append(f"[Google News] {title}")
    except Exception as e:
        print(f"Warning: Google News query '{query}' failed: {e}")

    return headlines
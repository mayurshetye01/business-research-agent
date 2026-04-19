# scraper.py
# Fetches raw signals from Reddit (web scrape), Hacker News, Google Trends,
# IndiaMART, Quora, Twitter/X, and Indian business news.
# No API keys required for any source.

import httpx
from bs4 import BeautifulSoup
from pytrends.request import TrendReq
from config import (
    GOOGLE_TRENDS_KEYWORDS,
    GOOGLE_TRENDS_TIMEFRAME,
    GOOGLE_TRENDS_GEO,
    INDIAMART_SEARCH_QUERIES,
    INDIAMART_BASE_URL,
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
}

REDDIT_SUBREDDITS = [
    "IndiaBusiness",
    "IndiaInvestments",
    "startups",
    "Entrepreneur",
    "smallbusiness",
    "SideProject",
    "business",
    "IndiaTech",
]
REDDIT_POST_LIMIT = 15


# ---------------------------------------------------------------------------
# Reddit — via old.reddit.com JSON endpoint (no auth needed)
# ---------------------------------------------------------------------------

def scrape_reddit() -> list[str]:
    signals = []
    for subreddit in REDDIT_SUBREDDITS:
        try:
            url = f"https://www.reddit.com/r/{subreddit}/hot.json?limit={REDDIT_POST_LIMIT}"
            response = httpx.get(url, headers=HEADERS, timeout=10, follow_redirects=True)
            if response.status_code != 200:
                continue
            data = response.json()
            posts = data.get("data", {}).get("children", [])
            for post in posts:
                post_data = post.get("data", {})
                title = post_data.get("title", "").strip()
                selftext = post_data.get("selftext", "")[:300].strip()
                if title:
                    text = f"Reddit r/{subreddit}: {title}"
                    if selftext:
                        text += f". {selftext}"
                    signals.append(text)
        except Exception:
            continue
    return signals


# ---------------------------------------------------------------------------
# Hacker News — via Algolia API (no auth needed)
# ---------------------------------------------------------------------------

def scrape_hacker_news() -> list[str]:
    signals = []
    queries = [
        "small business india",
        "product startup india",
        "physical product business",
        "local business opportunity",
        "manufacturing small scale",
    ]
    for query in queries:
        try:
            url = f"https://hn.algolia.com/api/v1/search?query={query.replace(' ', '+')}&tags=story&hitsPerPage=10"
            response = httpx.get(url, headers=HEADERS, timeout=10)
            data = response.json()
            for hit in data.get("hits", []):
                title = hit.get("title", "").strip()
                if title:
                    signals.append(f"Hacker News: {title}")
        except Exception:
            continue
    return signals


# ---------------------------------------------------------------------------
# Google Trends
# ---------------------------------------------------------------------------

def scrape_google_trends() -> list[str]:
    signals = []
    try:
        pytrends = TrendReq(hl="en-IN", tz=330)
        pytrends.build_payload(
            GOOGLE_TRENDS_KEYWORDS,
            timeframe=GOOGLE_TRENDS_TIMEFRAME,
            geo=GOOGLE_TRENDS_GEO,
        )
        related = pytrends.related_queries()
        for keyword, data in related.items():
            if data and data.get("top") is not None:
                top_queries = data["top"]["query"].tolist()[:10]
                signals.extend([f"Google Trends related to '{keyword}': {q}" for q in top_queries])
    except Exception:
        pass

    try:
        pytrends = TrendReq(hl="en-IN", tz=330)
        trending = pytrends.trending_searches(pn="india")
        signals.extend([f"Trending search in India: {term}" for term in trending[0].tolist()[:20]])
    except Exception:
        pass

    return signals


# ---------------------------------------------------------------------------
# IndiaMART
# ---------------------------------------------------------------------------

def scrape_indiamart() -> list[str]:
    signals = []
    for query in INDIAMART_SEARCH_QUERIES:
        try:
            url = f"{INDIAMART_BASE_URL}/search.mp?ss={query.replace(' ', '+')}"
            response = httpx.get(url, headers=HEADERS, timeout=10, follow_redirects=True)
            soup = BeautifulSoup(response.text, "html.parser")
            listings = soup.select(".prd-name, .prd-title, .title")[:15]
            for item in listings:
                text = item.get_text(strip=True)
                if text:
                    signals.append(f"IndiaMART listing: {text}")
        except Exception:
            continue
    return signals


# ---------------------------------------------------------------------------
# Quora — via Google search scrape
# ---------------------------------------------------------------------------

def scrape_quora() -> list[str]:
    signals = []
    queries = [
        "site:quora.com small business ideas india tier 2 tier 3",
        "site:quora.com product business ideas india 2024",
        "site:quora.com profitable business india small town",
    ]
    for query in queries:
        try:
            url = f"https://www.google.com/search?q={query.replace(' ', '+')}&num=10"
            response = httpx.get(url, headers=HEADERS, timeout=10, follow_redirects=True)
            soup = BeautifulSoup(response.text, "html.parser")
            results = soup.select("h3")[:10]
            for result in results:
                text = result.get_text(strip=True)
                if text:
                    signals.append(f"Quora discussion: {text}")
        except Exception:
            continue
    return signals


# ---------------------------------------------------------------------------
# Twitter/X — via Nitter
# ---------------------------------------------------------------------------

def scrape_twitter() -> list[str]:
    signals = []
    search_terms = [
        "small business india",
        "product startup india",
        "tier 2 tier 3 business india",
    ]
    nitter_instances = [
        "https://nitter.net",
        "https://nitter.privacydev.net",
    ]
    for term in search_terms:
        for instance in nitter_instances:
            try:
                url = f"{instance}/search?q={term.replace(' ', '+')}&f=tweets"
                response = httpx.get(url, headers=HEADERS, timeout=10, follow_redirects=True)
                if response.status_code != 200:
                    continue
                soup = BeautifulSoup(response.text, "html.parser")
                tweets = soup.select(".tweet-content")[:10]
                for tweet in tweets:
                    text = tweet.get_text(strip=True)
                    if text:
                        signals.append(f"Twitter/X: {text}")
                if tweets:
                    break
            except Exception:
                continue
    return signals


# ---------------------------------------------------------------------------
# YourStory & Inc42 — Indian startup/business news
# ---------------------------------------------------------------------------

def scrape_indian_business_news() -> list[str]:
    signals = []
    sources = [
        "https://yourstory.com/tag/small-business",
        "https://inc42.com/buzz/",
    ]
    for url in sources:
        try:
            response = httpx.get(url, headers=HEADERS, timeout=10, follow_redirects=True)
            soup = BeautifulSoup(response.text, "html.parser")
            headlines = soup.select("h2, h3")[:15]
            for h in headlines:
                text = h.get_text(strip=True)
                if text and len(text) > 20:
                    signals.append(f"India business news: {text}")
        except Exception:
            continue
    return signals


# ---------------------------------------------------------------------------
# Master scrape function
# ---------------------------------------------------------------------------

def scrape_all() -> list[str]:
    signals = []
    signals.extend(scrape_reddit())
    signals.extend(scrape_hacker_news())
    signals.extend(scrape_google_trends())
    signals.extend(scrape_indiamart())
    signals.extend(scrape_quora())
    signals.extend(scrape_twitter())
    signals.extend(scrape_indian_business_news())
    return signals
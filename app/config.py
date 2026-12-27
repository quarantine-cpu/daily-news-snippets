"""Application Configuration & News Feed Registry."""
import os
from pathlib import Path
from typing import List, Dict

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = os.getenv("DB_PATH", str(BASE_DIR / "news_snippets.db"))
PORT = int(os.getenv("PORT", 8000))
HOST = os.getenv("HOST", "0.0.0.0")
DEFAULT_REFRESH_INTERVAL_MINUTES = int(os.getenv("REFRESH_INTERVAL_MINUTES", 60))

# Pre-curated high quality public RSS/Atom news feeds
DEFAULT_FEEDS: List[Dict[str, str]] = [
    # Top / World News
    {
        "name": "BBC Top Stories",
        "url": "http://feeds.bbci.co.uk/news/rss.xml",
        "category": "World",
        "publisher": "BBC News",
        "icon": "globe"
    },
    {
        "name": "NPR News",
        "url": "https://feeds.npr.org/1001/rss.xml",
        "category": "World",
        "publisher": "NPR",
        "icon": "radio"
    },
    # Technology
    {
        "name": "TechCrunch",
        "url": "https://techcrunch.com/feed/",
        "category": "Technology",
        "publisher": "TechCrunch",
        "icon": "cpu"
    },
    {
        "name": "Ars Technica",
        "url": "https://feeds.arstechnica.com/arstechnica/index",
        "category": "Technology",
        "publisher": "Ars Technica",
        "icon": "terminal"
    },
    {
        "name": "The Verge",
        "url": "https://www.theverge.com/rss/index.xml",
        "category": "Technology",
        "publisher": "The Verge",
        "icon": "zap"
    },
    # Business & Markets
    {
        "name": "CNBC Top News",
        "url": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
        "category": "Business",
        "publisher": "CNBC",
        "icon": "trending-up"
    },
    {
        "name": "MarketWatch Top Stories",
        "url": "https://feeds.content.dowjones.io/public/rss/mw_topstories",
        "category": "Business",
        "publisher": "MarketWatch",
        "icon": "dollar-sign"
    },
    # Science & Space
    {
        "name": "NASA Breaking News",
        "url": "https://www.nasa.gov/news-release/feed/",
        "category": "Science",
        "publisher": "NASA",
        "icon": "compass"
    },
    {
        "name": "ScienceDaily Top",
        "url": "https://www.sciencedaily.com/rss/top/science.xml",
        "category": "Science",
        "publisher": "ScienceDaily",
        "icon": "flask-conical"
    },
    # Health
    {
        "name": "NYT Health News",
        "url": "https://rss.nytimes.com/services/xml/rss/nyt/Health.xml",
        "category": "Health",
        "publisher": "NYT Health",
        "icon": "heart-pulse"
    },
    # Entertainment & Culture
    {
        "name": "Variety",
        "url": "https://variety.com/feed/",
        "category": "Entertainment",
        "publisher": "Variety",
        "icon": "film"
    }
]

CATEGORIES = [
    {"id": "all", "label": "All Snippets", "icon": "newspaper"},
    {"id": "World", "label": "World & Top Stories", "icon": "globe"},
    {"id": "Technology", "label": "Technology", "icon": "cpu"},
    {"id": "Business", "label": "Business & Markets", "icon": "trending-up"},
    {"id": "Science", "label": "Science & Space", "icon": "compass"},
    {"id": "Health", "label": "Health & Wellness", "icon": "heart-pulse"},
    {"id": "Entertainment", "label": "Entertainment", "icon": "film"}
]

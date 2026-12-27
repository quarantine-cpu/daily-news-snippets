"""Asynchronous RSS/Atom news feed fetcher and article extractor."""
import asyncio
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
import feedparser
import httpx
from bs4 import BeautifulSoup
from app.config import DEFAULT_FEEDS
from app.database import get_active_feeds, upsert_snippet, update_feed_timestamp
from app.services.summarizer import summarize_article, clean_html

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

USER_AGENT = "DailyNewsSnippets/1.0 (+https://github.com/daily-news-snippets; Mozilla/5.0 compatible)"

def extract_image_url(entry: Any) -> Optional[str]:
    """Extract best available thumbnail or media image from RSS entry."""
    # 1. Check media_content
    if hasattr(entry, "media_content") and entry.media_content:
        for media in entry.media_content:
            if "url" in media and media.get("medium") == "image":
                return media["url"]
            if "url" in media and any(media["url"].endswith(ext) for ext in [".jpg", ".jpeg", ".png", ".webp"]):
                return media["url"]
        if "url" in entry.media_content[0]:
            return entry.media_content[0]["url"]
            
    # 2. Check media_thumbnail
    if hasattr(entry, "media_thumbnail") and entry.media_thumbnail:
        if isinstance(entry.media_thumbnail, list) and len(entry.media_thumbnail) > 0:
            return entry.media_thumbnail[0].get("url")
            
    # 3. Check enclosures
    if hasattr(entry, "enclosures") and entry.enclosures:
        for enc in entry.enclosures:
            if enc.get("type", "").startswith("image/") and "href" in enc:
                return enc["href"]
                
    # 4. Check embedded img tag inside summary/content
    raw_html = ""
    if hasattr(entry, "summary"):
        raw_html += entry.summary
    if hasattr(entry, "content"):
        for c in entry.content:
            raw_html += c.get("value", "")
            
    if raw_html:
        soup = BeautifulSoup(raw_html, "html.parser")
        img = soup.find("img")
        if img and img.get("src") and not img["src"].startswith("data:"):
            return img["src"]
            
    return None

def parse_published_date(entry: Any) -> str:
    """Parse RSS entry date or return current UTC ISO timestamp."""
    if hasattr(entry, "published_parsed") and entry.published_parsed:
        try:
            dt = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
            return dt.isoformat()
        except Exception:
            pass
    if hasattr(entry, "updated_parsed") and entry.updated_parsed:
        try:
            dt = datetime(*entry.updated_parsed[:6], tzinfo=timezone.utc)
            return dt.isoformat()
        except Exception:
            pass
    return datetime.now(timezone.utc).isoformat()

async def fetch_feed(client: httpx.AsyncClient, feed_info: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Fetch and process a single RSS/Atom feed."""
    url = feed_info["url"]
    category = feed_info.get("category", "World")
    publisher = feed_info.get("publisher", "News")
    feed_id = feed_info.get("id")
    
    snippets = []
    try:
        response = await client.get(url, timeout=12.0)
        if response.status_code != 200:
            logger.warning(f"Feed returned HTTP {response.status_code}: {url}")
            return []
            
        parsed = feedparser.parse(response.text)
        if not parsed.entries:
            logger.info(f"No entries found in feed: {url}")
            return []
            
        for entry in parsed.entries[:15]: # Take top 15 from each feed
            title = entry.get("title", "").strip()
            link = entry.get("link", "").strip()
            if not title or not link:
                continue
                
            raw_desc = entry.get("summary", "")
            if hasattr(entry, "content") and entry.content:
                raw_desc = entry.content[0].get("value", raw_desc)
                
            image_url = extract_image_url(entry)
            pub_date = parse_published_date(entry)
            
            snippet_dict = summarize_article(
                title=title,
                raw_content=raw_desc,
                default_category=category,
                publisher=publisher
            )
            
            snippet_dict["url"] = link
            snippet_dict["image_url"] = image_url or ""
            snippet_dict["published_at"] = pub_date
            snippet_dict["source_type"] = "rss"
            
            upsert_snippet(snippet_dict)
            snippets.append(snippet_dict)
            
        if feed_id:
            update_feed_timestamp(feed_id)
            
    except Exception as e:
        logger.error(f"Error fetching feed {url}: {str(e)}")
        
    return snippets

async def fetch_all_feeds() -> int:
    """Fetch all active news feeds concurrently and save snippets."""
    feeds = get_active_feeds()
    if not feeds:
        feeds = DEFAULT_FEEDS
        
    headers = {"User-Agent": USER_AGENT}
    async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
        tasks = [fetch_feed(client, f) for f in feeds]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
    total_fetched = sum(len(r) for r in results if isinstance(r, list))
    logger.info(f"Successfully processed {total_fetched} news snippets from {len(feeds)} feeds.")
    
    # If no feeds succeeded (e.g. offline environment), seed sample public daily news
    if total_fetched == 0:
        seed_sample_news()
        
    return total_fetched

def seed_sample_news() -> None:
    """Seed comprehensive sample daily news snippets if feeds are unavailable or fresh setup."""
    sample_data = [
        {
            "title": "Global AI Safety Alliance Agrees on Standardized Open Source Benchmarking Framework",
            "summary": "International researchers and top AI institutions announced a unified open-source framework today to benchmark multi-modal model capabilities and security alignments across global cloud infrastructures.",
            "bullet_points": [
                "📌 Global consortium launches standardized open-source benchmarks for frontier models.",
                "🔍 Focuses on cross-platform stress tests, real-time safety evaluation, and automated red-teaming.",
                "💡 Enables developers and policymakers to verify model robustness before enterprise rollout."
            ],
            "content": "International researchers and top AI institutions announced a unified open-source framework today to benchmark multi-modal model capabilities and security alignments across global cloud infrastructures. The framework aims to harmonize safety testing, making it easier for engineering teams to comply with evolving international safety protocols.",
            "url": "https://example.com/news/global-ai-safety-benchmarks",
            "image_url": "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=800&auto=format&fit=crop&q=80",
            "category": "Technology",
            "publisher": "Tech Wire",
            "published_at": datetime.now(timezone.utc).isoformat(),
            "reading_time_min": 1,
            "is_breaking": 1,
            "source_type": "manual"
        },
        {
            "title": "Clean Energy Generation Crosses Record 40% Share of Global Electricity Grid",
            "summary": "Solar, wind, and next-generation storage capacity reached a historic milestone this quarter, supplying over 40% of electricity worldwide following aggressive grid modernization investments.",
            "bullet_points": [
                "📌 Renewable power sources supplied over 40% of worldwide electricity this quarter.",
                "🔍 Rapid solar installations and high-density battery storage drove major regional gains.",
                "💡 Accelerates international targets to achieve carbon-neutral energy grids ahead of 2035 schedules."
            ],
            "content": "Solar, wind, and next-generation storage capacity reached a historic milestone this quarter, supplying over 40% of electricity worldwide following aggressive grid modernization investments. Industry reports indicate cost-per-megawatt reductions contributed directly to accelerated adoption across industrial sectors.",
            "url": "https://example.com/news/clean-energy-record-milestone",
            "image_url": "https://images.unsplash.com/photo-1509391365360-2e959784a276?w=800&auto=format&fit=crop&q=80",
            "category": "Science",
            "publisher": "Science Daily",
            "published_at": datetime.now(timezone.utc).isoformat(),
            "reading_time_min": 1,
            "is_breaking": 0,
            "source_type": "manual"
        },
        {
            "title": "Global Central Banks Report Moderate Inflation Growth as Supply Chains Stabilize",
            "summary": "Leading economic policy councils reported a steady return toward baseline inflation targets this month, supported by normalized freight logistics and resilient consumer indices.",
            "bullet_points": [
                "📌 Global inflation metrics stabilized within forecasted target bands across key economies.",
                "🔍 Shipping container rates and wholesale commodity prices trended toward pre-volatility averages.",
                "💡 Sets the stage for balanced monetary policies and expanded tech infrastructure financing."
            ],
            "content": "Leading economic policy councils reported a steady return toward baseline inflation targets this month, supported by normalized freight logistics and resilient consumer indices. Central bankers noted that persistent productivity gains from digital automation continue to curb cost pressures.",
            "url": "https://example.com/news/global-inflation-stabilization",
            "image_url": "https://images.unsplash.com/photo-1590283603385-17ffb3a7f29f?w=800&auto=format&fit=crop&q=80",
            "category": "Business",
            "publisher": "Market Pulse",
            "published_at": datetime.now(timezone.utc).isoformat(),
            "reading_time_min": 1,
            "is_breaking": 0,
            "source_type": "manual"
        },
        {
            "title": "NASA James Webb Space Telescope Detects Atmospheric Water Vapor on Nearby Exoplanet",
            "summary": "Astronomers analyzing spectroscopic data from the James Webb Space Telescope have identified definitive chemical signatures of atmospheric water vapor in the habitable zone of a nearby star system.",
            "bullet_points": [
                "📌 Deep space telescope confirms distinct water vapor absorption lines in exoplanet atmosphere.",
                "🔍 Located approximately 48 light-years away in an orbit capable of supporting moderate surface temperatures.",
                "💡 Opens new avenues for high-resolution planetary characterization and bio-signature searches."
            ],
            "content": "Astronomers analyzing spectroscopic data from the James Webb Space Telescope have identified definitive chemical signatures of atmospheric water vapor in the habitable zone of a nearby star system. The discovery represents one of the clearest atmospheric readings recorded to date.",
            "url": "https://example.com/news/jwst-exoplanet-water-discovery",
            "image_url": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?w=800&auto=format&fit=crop&q=80",
            "category": "Science",
            "publisher": "NASA Deep Space",
            "published_at": datetime.now(timezone.utc).isoformat(),
            "reading_time_min": 1,
            "is_breaking": 1,
            "source_type": "manual"
        },
        {
            "title": "Next-Gen Preventive Cardiology Study Demonstrates 30% Reduction in Arterial Risks",
            "summary": "A comprehensive multi-center clinical study published in leading medical journals demonstrates that personalized dietary biomarkers and early lipid profiling reduce cardiac risks by nearly a third.",
            "bullet_points": [
                "📌 Groundbreaking longitudinal health trial reveals significant reduction in cardiovascular events.",
                "🔍 Combines genomic biomarker screening with customized preventive lifestyle interventions.",
                "💡 Paves the way for proactive preventive clinical standards worldwide."
            ],
            "content": "A comprehensive multi-center clinical study published in leading medical journals demonstrates that personalized dietary biomarkers and early lipid profiling reduce cardiac risks by nearly a third. Public health authorities are reviewing the data for updated guidelines.",
            "url": "https://example.com/news/preventive-cardiology-breakthrough",
            "image_url": "https://images.unsplash.com/photo-1505751172876-fa1923c5c528?w=800&auto=format&fit=crop&q=80",
            "category": "Health",
            "publisher": "Medical Journal",
            "published_at": datetime.now(timezone.utc).isoformat(),
            "reading_time_min": 1,
            "is_breaking": 0,
            "source_type": "manual"
        },
        {
            "title": "International Film Festival Celebrates Breakthrough Independent Documentaries",
            "summary": "Filmmakers from over 45 countries gathered this week as prestigious jury honors were awarded to groundbreaking independent documentaries exploring global wildlife conservation and human resilience.",
            "bullet_points": [
                "📌 Annual international film festival honors top cinematic works in documentary storytelling.",
                "🔍 Highlights independent creators utilizing innovative drone cinematography and indigenous narratives.",
                "💡 Global streaming platforms announce distribution acquisitions for selected festival winners."
            ],
            "content": "Filmmakers from over 45 countries gathered this week as prestigious jury honors were awarded to groundbreaking independent documentaries exploring global wildlife conservation and human resilience. Industry leaders noted an unprecedented audience interest in authentic ecological narratives.",
            "url": "https://example.com/news/international-film-festival-awards",
            "image_url": "https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=800&auto=format&fit=crop&q=80",
            "category": "Entertainment",
            "publisher": "Culture Today",
            "published_at": datetime.now(timezone.utc).isoformat(),
            "reading_time_min": 1,
            "is_breaking": 0,
            "source_type": "manual"
        }
    ]
    
    for item in sample_data:
        upsert_snippet(item)
    logger.info("Seeded initial high-quality daily news snippets.")

async def fetch_url_snippet(url: str, custom_category: str = "World") -> Dict[str, Any]:
    """Fetch any single URL entered by user, parse metadata & generate snippet."""
    headers = {"User-Agent": USER_AGENT}
    async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
        response = await client.get(url, timeout=10.0)
        response.raise_for_status()
        
    soup = BeautifulSoup(response.text, "html.parser")
    
    # Title extraction
    title = ""
    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        title = og_title["content"].strip()
    elif soup.title and soup.title.string:
        title = soup.title.string.strip()
    else:
        title = url
        
    # Image extraction
    image_url = ""
    og_image = soup.find("meta", property="og:image")
    if og_image and og_image.get("content"):
        image_url = og_image["content"].strip()
        
    # Publisher / Site name
    publisher = "Web Article"
    og_site = soup.find("meta", property="og:site_name")
    if og_site and og_site.get("content"):
        publisher = og_site["content"].strip()
        
    # Content extraction
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
        tag.decompose()
        
    paragraphs = soup.find_all("p")
    text_content = " ".join([p.get_text().strip() for p in paragraphs if len(p.get_text().strip()) > 20])
    
    snippet = summarize_article(
        title=title,
        raw_content=text_content,
        default_category=custom_category,
        publisher=publisher
    )
    
    snippet["url"] = url
    snippet["image_url"] = image_url
    snippet["published_at"] = datetime.now(timezone.utc).isoformat()
    snippet["source_type"] = "manual"
    
    snippet_id = upsert_snippet(snippet)
    snippet["id"] = snippet_id
    return snippet

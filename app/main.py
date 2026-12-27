"""FastAPI Application Entrypoint and REST API routes for Daily News Snippets."""
import os
from contextlib import asynccontextmanager
from typing import Optional, List
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks, status
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, PlainTextResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl

from app.config import CATEGORIES, PORT, HOST
from app.database import (
    init_db,
    get_snippets,
    get_snippet_by_id,
    toggle_bookmark,
    upsert_snippet,
    get_stats
)
from app.services.summarizer import summarize_article
from app.services.news_fetcher import fetch_all_feeds, fetch_url_snippet, seed_sample_news
from app.services.scheduler import scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup & shutdown events."""
    init_db()
    # If database is fresh, ensure initial snippets exist immediately
    stats = get_stats()
    if stats["total_snippets"] == 0:
        seed_sample_news()
    scheduler.start()
    yield
    scheduler.stop()

app = FastAPI(
    title="Daily News Snippets API",
    description="Real-time public news aggregator & AI-powered snippet digest service.",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for cross-origin client apps
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files directory
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Request Models
class CreateCustomSnippetRequest(BaseModel):
    title: str
    content: str
    category: str = "World"
    publisher: str = "Community / Editorial"
    url: Optional[str] = None
    image_url: Optional[str] = None
    is_breaking: bool = False

class ParseUrlRequest(BaseModel):
    url: str
    category: str = "World"

# Routes
@app.get("/", include_in_schema=False)
async def serve_index():
    """Serve single-page frontend application."""
    index_file = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "Daily News Snippets API is running. UI index.html not found."}

@app.get("/api/health")
async def health_check():
    """Service health and uptime endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "daily-news-snippets-api"
    }

@app.get("/api/categories")
async def list_categories():
    """Retrieve news categories and metadata."""
    return CATEGORIES

@app.get("/api/stats")
async def get_system_stats():
    """Retrieve aggregate statistics."""
    return get_stats()

@app.get("/api/snippets")
async def list_snippets(
    category: Optional[str] = Query(None, description="Filter by category (e.g. World, Technology, Business)"),
    q: Optional[str] = Query(None, description="Search keyword in title, summary or publisher"),
    bookmarked: bool = Query(False, description="Filter only bookmarked items"),
    breaking: bool = Query(False, description="Filter only breaking news items"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """Retrieve news snippets with dynamic filtering and pagination."""
    items = get_snippets(
        category=category,
        query=q,
        bookmarked_only=bookmarked,
        breaking_only=breaking,
        limit=limit,
        offset=offset
    )
    return {
        "count": len(items),
        "snippets": items
    }

@app.get("/api/snippets/{snippet_id}")
async def get_single_snippet(snippet_id: int):
    """Retrieve a single news snippet by ID."""
    snippet = get_snippet_by_id(snippet_id)
    if not snippet:
        raise HTTPException(status_code=404, detail="News snippet not found.")
    return snippet

@app.post("/api/snippets/{snippet_id}/bookmark")
async def toggle_snippet_bookmark(snippet_id: int):
    """Toggle bookmark status for a snippet."""
    new_state = toggle_bookmark(snippet_id)
    if new_state is None:
        raise HTTPException(status_code=404, detail="News snippet not found.")
    return {"snippet_id": snippet_id, "is_bookmarked": new_state}

@app.post("/api/refresh", status_code=status.HTTP_202_ACCEPTED)
async def trigger_refresh(background_tasks: BackgroundTasks):
    """Trigger background refresh of all live RSS news feeds."""
    background_tasks.add_task(fetch_all_feeds)
    return {"message": "News feed synchronization initiated in background."}

@app.post("/api/snippets", status_code=status.HTTP_201_CREATED)
async def create_custom_snippet(payload: CreateCustomSnippetRequest):
    """Create a manual news snippet with automatic summarization & key bullet extraction."""
    processed = summarize_article(
        title=payload.title,
        raw_content=payload.content,
        default_category=payload.category,
        publisher=payload.publisher
    )
    
    unique_url = payload.url or f"https://local.daily-news.app/snippet/{int(datetime.now(timezone.utc).timestamp()*1000)}"
    processed["url"] = unique_url
    processed["image_url"] = payload.image_url or ""
    processed["published_at"] = datetime.now(timezone.utc).isoformat()
    processed["is_breaking"] = payload.is_breaking
    processed["source_type"] = "manual"
    
    snippet_id = upsert_snippet(processed)
    processed["id"] = snippet_id
    return processed

@app.post("/api/parse-url")
async def parse_external_article(payload: ParseUrlRequest):
    """Extract, summarize, and save a snippet from any public article URL."""
    try:
        snippet = await fetch_url_snippet(payload.url, custom_category=payload.category)
        return snippet
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch or parse URL: {str(e)}")

@app.get("/api/export")
async def export_digest(
    format: str = Query("markdown", pattern="^(markdown|json)$"),
    category: Optional[str] = None
):
    """Export daily snippets digest in Markdown or JSON format."""
    snippets = get_snippets(category=category, limit=100)
    
    if format == "json":
        return snippets
        
    # Generate Markdown format digest
    today_str = datetime.now(timezone.utc).strftime("%B %d, %Y")
    lines = [
        f"# 📰 Daily News Snippets Digest — {today_str}",
        f"*Curated briefing of the latest public daily news and key takeaways.*",
        "",
        "---",
        ""
    ]
    
    for item in snippets:
        cat_tag = f"`{item['category']}`"
        pub = f"**{item['publisher']}**"
        lines.append(f"### {item['title']}")
        lines.append(f"{cat_tag} | {pub} | ⏱️ {item['reading_time_min']} min read | [Read Full Article]({item['url']})")
        lines.append("")
        lines.append(f"> {item['summary']}")
        lines.append("")
        lines.append("**Key Takeaways:**")
        for bullet in item.get("bullet_points", []):
            lines.append(f"- {bullet}")
        lines.append("")
        lines.append("---")
        lines.append("")
        
    markdown_content = "\n".join(lines)
    return PlainTextResponse(content=markdown_content, media_type="text/markdown")

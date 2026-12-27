"""SQLite Database layer and data access methods for News Snippets."""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional
from app.config import DB_PATH, DEFAULT_FEEDS

def get_db_connection() -> sqlite3.Connection:
    """Create and return a SQLite database connection with row factory."""
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=20.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn

def init_db() -> None:
    """Initialize database tables and seed default feeds if empty."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # News Snippets Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS snippets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                summary TEXT NOT NULL,
                bullet_points TEXT NOT NULL, -- JSON string array
                content TEXT,
                url TEXT UNIQUE NOT NULL,
                image_url TEXT,
                category TEXT NOT NULL DEFAULT 'World',
                publisher TEXT NOT NULL,
                published_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                reading_time_min INTEGER NOT NULL DEFAULT 1,
                is_bookmarked INTEGER NOT NULL DEFAULT 0,
                is_breaking INTEGER NOT NULL DEFAULT 0,
                source_type TEXT NOT NULL DEFAULT 'rss'
            );
        """)
        
        # News Feeds Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS feeds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                url TEXT UNIQUE NOT NULL,
                category TEXT NOT NULL,
                publisher TEXT NOT NULL,
                icon TEXT DEFAULT 'rss',
                is_active INTEGER NOT NULL DEFAULT 1,
                last_fetched_at TEXT
            );
        """)
        
        # Indexes for fast querying
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_snippets_category ON snippets (category);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_snippets_published_at ON snippets (published_at DESC);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_snippets_is_bookmarked ON snippets (is_bookmarked);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_snippets_is_breaking ON snippets (is_breaking);")
        
        # Seed default feeds if feeds table is empty
        cursor.execute("SELECT COUNT(*) FROM feeds")
        if cursor.fetchone()[0] == 0:
            for feed in DEFAULT_FEEDS:
                cursor.execute("""
                    INSERT OR IGNORE INTO feeds (name, url, category, publisher, icon, is_active)
                    VALUES (?, ?, ?, ?, ?, 1)
                """, (feed["name"], feed["url"], feed["category"], feed["publisher"], feed.get("icon", "rss")))
                
        conn.commit()

def upsert_snippet(data: Dict[str, Any]) -> Optional[int]:
    """Insert or update a news snippet based on unique URL."""
    bullets = data.get("bullet_points", [])
    bullets_json = json.dumps(bullets) if isinstance(bullets, list) else json.dumps([])
    
    now_iso = datetime.now(timezone.utc).isoformat()
    pub_iso = data.get("published_at") or now_iso
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO snippets (
                title, summary, bullet_points, content, url, image_url,
                category, publisher, published_at, created_at, reading_time_min,
                is_breaking, source_type
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET
                title = excluded.title,
                summary = excluded.summary,
                bullet_points = excluded.bullet_points,
                content = coalesce(excluded.content, snippets.content),
                image_url = coalesce(excluded.image_url, snippets.image_url),
                category = excluded.category,
                publisher = excluded.publisher,
                is_breaking = excluded.is_breaking,
                reading_time_min = excluded.reading_time_min
            RETURNING id;
        """, (
            data["title"].strip(),
            data["summary"].strip(),
            bullets_json,
            data.get("content", ""),
            data["url"].strip(),
            data.get("image_url", ""),
            data.get("category", "World"),
            data.get("publisher", "Unknown"),
            pub_iso,
            now_iso,
            data.get("reading_time_min", 1),
            1 if data.get("is_breaking") else 0,
            data.get("source_type", "rss")
        ))
        row = cursor.fetchone()
        conn.commit()
        return row[0] if row else None

def get_snippets(
    category: Optional[str] = None,
    query: Optional[str] = None,
    bookmarked_only: bool = False,
    breaking_only: bool = False,
    limit: int = 50,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """Retrieve news snippets with optional category, search query, bookmark, and pagination."""
    conditions = []
    params: List[Any] = []
    
    if category and category.lower() != "all":
        conditions.append("category = ?")
        params.append(category)
        
    if bookmarked_only:
        conditions.append("is_bookmarked = 1")
        
    if breaking_only:
        conditions.append("is_breaking = 1")
        
    if query and query.strip():
        q_pattern = f"%{query.strip()}%"
        conditions.append("(title LIKE ? OR summary LIKE ? OR publisher LIKE ? OR content LIKE ?)")
        params.extend([q_pattern, q_pattern, q_pattern, q_pattern])
        
    where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
    sql = f"""
        SELECT * FROM snippets
        {where_clause}
        ORDER BY is_breaking DESC, published_at DESC
        LIMIT ? OFFSET ?;
    """
    params.extend([limit, offset])
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        result = []
        for row in rows:
            item = dict(row)
            try:
                item["bullet_points"] = json.loads(item["bullet_points"])
            except Exception:
                item["bullet_points"] = []
            result.append(item)
        return result

def get_snippet_by_id(snippet_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve a single snippet by ID."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM snippets WHERE id = ?", (snippet_id,))
        row = cursor.fetchone()
        if not row:
            return None
        item = dict(row)
        try:
            item["bullet_points"] = json.loads(item["bullet_points"])
        except Exception:
            item["bullet_points"] = []
        return item

def toggle_bookmark(snippet_id: int) -> Optional[bool]:
    """Toggle the bookmark state of a snippet. Returns the new bookmark state."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT is_bookmarked FROM snippets WHERE id = ?", (snippet_id,))
        row = cursor.fetchone()
        if not row:
            return None
        new_state = 0 if row["is_bookmarked"] == 1 else 1
        cursor.execute("UPDATE snippets SET is_bookmarked = ? WHERE id = ?", (new_state, snippet_id))
        conn.commit()
        return bool(new_state)

def get_active_feeds() -> List[Dict[str, Any]]:
    """Get all active news feeds."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM feeds WHERE is_active = 1")
        return [dict(r) for r in cursor.fetchall()]

def update_feed_timestamp(feed_id: int) -> None:
    """Update last fetched timestamp for a feed."""
    now_iso = datetime.now(timezone.utc).isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE feeds SET last_fetched_at = ? WHERE id = ?", (now_iso, feed_id))
        conn.commit()

def get_stats() -> Dict[str, Any]:
    """Get aggregate summary stats for news snippets."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM snippets")
        total_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM snippets WHERE is_bookmarked = 1")
        bookmarked_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM snippets WHERE is_breaking = 1")
        breaking_count = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT category, COUNT(*) as count 
            FROM snippets 
            GROUP BY category 
            ORDER BY count DESC
        """)
        cat_rows = cursor.fetchall()
        category_counts = {r["category"]: r["count"] for r in cat_rows}
        
        cursor.execute("SELECT COUNT(DISTINCT publisher) FROM snippets")
        sources_count = cursor.fetchone()[0]
        
        return {
            "total_snippets": total_count,
            "bookmarked_count": bookmarked_count,
            "breaking_count": breaking_count,
            "sources_count": sources_count,
            "category_distribution": category_counts
        }

def cleanup_old_snippets(days_to_keep: int = 14) -> int:
    """Remove snippets older than specified days, keeping bookmarked ones."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            DELETE FROM snippets
            WHERE is_bookmarked = 0
            AND datetime(created_at) < datetime('now', '-' || ? || ' days')
        """, (days_to_keep,))
        deleted = cursor.rowcount
        conn.commit()
        return deleted

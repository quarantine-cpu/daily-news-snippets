"""News content cleaning, bullet point extraction, and snippet summarizer."""
import re
import math
from typing import List, Dict, Any, Tuple
from bs4 import BeautifulSoup

def clean_html(raw_html: str) -> str:
    """Strip HTML tags, inline scripts, styles, and collapse excess whitespace."""
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    
    # Remove script, style, and media embeds that might leak text
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()
        
    text = soup.get_text(separator=" ")
    text = re.sub(r"\s+", " ", text).strip()
    return text

def calculate_reading_time(text: str, wpm: int = 200) -> int:
    """Estimate reading time in minutes (minimum 1 minute)."""
    words = len(text.split())
    minutes = max(1, math.ceil(words / wpm))
    return minutes

def is_breaking_news(title: str, summary: str) -> bool:
    """Check if the title or summary contains breaking news triggers."""
    triggers = [
        r"\bbreaking\b",
        r"\balert\b",
        r"\bjust in\b",
        r"\burgent\b",
        r"\bdeveloping story\b",
        r"\bflash\b"
    ]
    combined = f"{title} {summary}".lower()
    for pattern in triggers:
        if re.search(pattern, combined):
            return True
    return False

def split_into_sentences(text: str) -> List[str]:
    """Split text into sentences cleanly."""
    if not text:
        return []
    # Match sentence boundaries while preserving acronyms/numbers reasonably
    sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"“])', text)
    cleaned = [s.strip() for s in sentences if len(s.strip()) > 15]
    return cleaned

def generate_bullet_points(title: str, summary: str, full_content: str = "") -> List[str]:
    """
    Extract structured 3-bullet takeaways from news text:
    1. Core Event / Headline fact
    2. Key Details / Context
    3. Impact / Significance
    """
    combined_text = f"{summary} {full_content}".strip()
    sentences = split_into_sentences(combined_text)
    
    bullets: List[str] = []
    
    # Bullet 1: Core development
    if sentences:
        first_sent = sentences[0]
        # Avoid duplicating title word-for-word if identical
        if first_sent.lower() == title.lower():
            if len(sentences) > 1:
                bullets.append(f"📌 {sentences[1]}")
            else:
                bullets.append(f"📌 {first_sent}")
        else:
            bullets.append(f"📌 {first_sent}")
    else:
        bullets.append(f"📌 {title}")
        
    # Bullet 2: Key Details
    if len(sentences) > 1:
        # Pick the second or third most substantive sentence
        detail_cand = next((s for s in sentences[1:] if len(s) > 30 and s != bullets[0][2:]), None)
        if detail_cand:
            bullets.append(f"🔍 {detail_cand}")
        else:
            bullets.append(f"🔍 Key updates are currently unfolding as confirmed by reporting sources.")
    else:
        bullets.append(f"🔍 Key reporting and updates continue to develop around this event.")
        
    # Bullet 3: Why It Matters / Significance
    if len(sentences) > 2:
        impact_cand = next((s for s in reversed(sentences) if len(s) > 25 and f"🔍 {s}" not in bullets and f"📌 {s}" not in bullets), None)
        if impact_cand:
            bullets.append(f"💡 {impact_cand}")
        else:
            bullets.append(f"💡 Highlights crucial shifts in the industry and ongoing global discussions.")
    else:
        bullets.append(f"💡 Marks a notable development to monitor for upcoming market and policy impacts.")
        
    return bullets[:3]

def summarize_article(
    title: str,
    raw_content: str,
    default_category: str = "World",
    publisher: str = "News"
) -> Dict[str, Any]:
    """Generate a clean structured news snippet payload."""
    cleaned = clean_html(raw_content)
    
    # Concise 60-second summary (up to ~350 chars or first 2 sentences)
    sentences = split_into_sentences(cleaned)
    if len(sentences) >= 2:
        snippet_summary = f"{sentences[0]} {sentences[1]}"
    elif len(sentences) == 1:
        snippet_summary = sentences[0]
    else:
        snippet_summary = cleaned[:300] if cleaned else title
        
    if len(snippet_summary) > 450:
        snippet_summary = snippet_summary[:447].rstrip() + "..."
        
    bullets = generate_bullet_points(title, snippet_summary, cleaned)
    reading_time = calculate_reading_time(cleaned if cleaned else snippet_summary)
    breaking = is_breaking_news(title, snippet_summary)
    
    return {
        "title": title.strip(),
        "summary": snippet_summary,
        "bullet_points": bullets,
        "content": cleaned[:2000] if cleaned else snippet_summary,
        "reading_time_min": reading_time,
        "is_breaking": breaking,
        "category": default_category,
        "publisher": publisher
    }

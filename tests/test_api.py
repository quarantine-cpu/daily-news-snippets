"""Integration and endpoint verification tests for Daily News Snippets API."""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db
from app.services.news_fetcher import seed_sample_news

@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Ensure database is initialized with seed data for tests."""
    init_db()
    seed_sample_news()

@pytest.fixture
def client():
    return TestClient(app)

def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data

def test_categories_endpoint(client):
    response = client.get("/api/categories")
    assert response.status_code == 200
    categories = response.json()
    assert len(categories) >= 5
    ids = [c["id"] for c in categories]
    assert "World" in ids
    assert "Technology" in ids
    assert "Business" in ids

def test_list_snippets(client):
    response = client.get("/api/snippets")
    assert response.status_code == 200
    data = response.json()
    assert "snippets" in data
    assert data["count"] > 0
    first = data["snippets"][0]
    assert "title" in first
    assert "summary" in first
    assert "bullet_points" in first

def test_filter_by_category(client):
    response = client.get("/api/snippets?category=Technology")
    assert response.status_code == 200
    data = response.json()
    for item in data["snippets"]:
        assert item["category"] == "Technology"

def test_search_query(client):
    response = client.get("/api/snippets?q=AI")
    assert response.status_code == 200
    data = response.json()
    assert "snippets" in data

def test_create_and_bookmark_snippet(client):
    new_snippet = {
        "title": "Automated Space Capsule Returns with Asteroid Minerals",
        "content": "A commercial recovery mission returned safely to the Pacific landing zone today carrying 500 grams of pristine asteroidal carbonaceous material. Planetary scientists expect the isotopes will provide unprecedented insights into the origins of water in the inner solar system.",
        "category": "Science",
        "publisher": "AstroTech Daily",
        "is_breaking": True
    }
    
    # Create snippet
    post_res = client.post("/api/snippets", json=new_snippet)
    assert post_res.status_code == 201
    created = post_res.json()
    snippet_id = created["id"]
    assert snippet_id is not None
    assert len(created["bullet_points"]) == 3
    
    # Get snippet by ID
    get_res = client.get(f"/api/snippets/{snippet_id}")
    assert get_res.status_code == 200
    assert get_res.json()["title"] == new_snippet["title"]
    
    # Bookmark snippet
    bm_res = client.post(f"/api/snippets/{snippet_id}/bookmark")
    assert bm_res.status_code == 200
    assert bm_res.json()["is_bookmarked"] is True
    
    # Unbookmark
    unbm_res = client.post(f"/api/snippets/{snippet_id}/bookmark")
    assert unbm_res.status_code == 200
    assert unbm_res.json()["is_bookmarked"] is False

def test_stats_endpoint(client):
    response = client.get("/api/stats")
    assert response.status_code == 200
    stats = response.json()
    assert stats["total_snippets"] > 0
    assert "category_distribution" in stats

def test_export_endpoints(client):
    # Markdown format
    res_md = client.get("/api/export?format=markdown")
    assert res_md.status_code == 200
    assert "# 📰 Daily News Snippets Digest" in res_md.text
    
    # JSON format
    res_json = client.get("/api/export?format=json")
    assert res_json.status_code == 200
    items = res_json.json()
    assert isinstance(items, list)

def test_official_pages_and_pwa_assets(client):
    for route in ["/about", "/privacy", "/terms", "/offline"]:
        res = client.get(route)
        assert res.status_code == 200
        assert "text/html" in res.headers.get("content-type", "")

    sw = client.get("/sw.js")
    assert sw.status_code == 200
    assert sw.headers.get("service-worker-allowed") == "/"

    manifest = client.get("/manifest.webmanifest")
    assert manifest.status_code == 200
    data = manifest.json()
    assert data["display"] == "standalone"
    assert len(data["icons"]) >= 3

    for icon in ["/favicon.ico", "/static/icons/icon-192.png", "/static/icons/icon-512.png", "/static/icons/icon-maskable-512.png"]:
        assert client.get(icon).status_code == 200

    assert client.get("/robots.txt").status_code == 200
    assert "<urlset" in client.get("/sitemap.xml").text
    assert isinstance(client.get("/.well-known/assetlinks.json").json(), list)

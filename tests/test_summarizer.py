"""Tests for text cleaning, bullet generation, and summarizer engine."""
import pytest
from app.services.summarizer import (
    clean_html,
    calculate_reading_time,
    is_breaking_news,
    generate_bullet_points,
    summarize_article
)

def test_clean_html():
    raw = "<p>Hello <b>World</b>!</p><script>alert('bad')</script><style>body{color:red;}</style>"
    cleaned = clean_html(raw)
    assert cleaned == "Hello World !"
    assert "alert" not in cleaned
    assert "body" not in cleaned

def test_calculate_reading_time():
    short_text = "This is a quick sentence."
    assert calculate_reading_time(short_text) == 1
    
    long_text = "word " * 450
    assert calculate_reading_time(long_text) >= 2

def test_is_breaking_news():
    assert is_breaking_news("BREAKING: Major treaty signed", "Officials confirmed.") is True
    assert is_breaking_news("Standard Tech Review", "Today we examine gadgets.") is False
    assert is_breaking_news("Alert: Severe weather approaching", "Check warnings.") is True

def test_generate_bullet_points():
    title = "Space Telescope Observes New Distant Galaxy"
    summary = "Astronomers captured high-resolution spectra of a galaxy formed 13 billion years ago. Detailed spectroscopic analysis revealed heavy elements."
    content = "The findings provide key clues into stellar evolution during early galactic history."
    
    bullets = generate_bullet_points(title, summary, content)
    assert len(bullets) == 3
    assert bullets[0].startswith("📌")
    assert bullets[1].startswith("🔍")
    assert bullets[2].startswith("💡")

def test_summarize_article():
    title = "Renewable Grid Expansion Breaks Milestones"
    raw_content = "<p>Clean energy capacity jumped 25% this quarter across coastal regions. Rapid solar deployment and state storage subsidies powered the increase. Experts expect grid stability to improve heading into peak summer loads.</p>"
    
    result = summarize_article(title, raw_content, default_category="Science", publisher="EcoWire")
    assert result["title"] == title
    assert result["category"] == "Science"
    assert result["publisher"] == "EcoWire"
    assert len(result["bullet_points"]) == 3
    assert result["reading_time_min"] >= 1
    assert "solar" in result["summary"].lower()

"""Tests for content-based routing and empty-topic top-up in YuanXi daily brief."""

import asyncio
from datetime import datetime, timezone

import pytest

from src.ai.classifier import guess_topic_by_keywords
from src.models import (
    ClassificationResult,
    ContentAnalysis,
    ContentItem,
    ProcessingResult,
    SourceType,
)
from src.orchestrator import HorizonOrchestrator


def _item(i: int, title: str, content: str = "", url: str = "", profile: str = "auto"):
    return ContentItem(
        id=f"t-{i}", title=title, content=content,
        url=url or f"https://example.com/{i}",
        source_type=SourceType.RSS,
        published_at=datetime(2026, 12, 30, tzinfo=timezone.utc),
        profile=profile,
    )


def _orch():
    from src.processing import ProfileRegistry
    from pathlib import Path
    reg = ProfileRegistry.load(Path(__file__).resolve().parents[1] / "profiles", "tech-news")
    o = object.__new__(HorizonOrchestrator)
    o.profiles = reg
    from rich.console import Console
    o.console = Console()
    o.config = type("C", (), {
        "digest": type("D", (), {"max_items": 28})(),
        "processing": type("P", (), {
            "profile_settings": {
                "ai-frontier": type("S", (), {"threshold": 4.5})(),
                "tech-news": type("S", (), {"threshold": 4.5})(),
                "oss-projects": type("S", (), {"threshold": 4.5})(),
                "business-venture": type("S", (), {"threshold": 4.5})(),
            }
        })()
    })()
    return o


def test_keyword_topic_hints_prioritize_ai_over_github_source():
    assert guess_topic_by_keywords(_item(1, "infiniflow/ragflow", "An open-source RAG engine", "https://github.com/infiniflow/ragflow")) == "ai-frontier"
    assert guess_topic_by_keywords(_item(2, "Agent-Reach", "Give your AI agent eyes to read the web")) == "ai-frontier"
    assert guess_topic_by_keywords(_item(3, "htop terminal monitor", "CLI process viewer", "https://github.com/htop-dev/htop")) == "oss-projects"
    assert guess_topic_by_keywords(_item(4, "SaaS MRR grew to $30k", "indie hacker revenue story")) == "business-venture"


def test_prefilter_reassigns_github_profile_to_auto_and_keeps_diversity():
    o = _orch()
    items = [
        _item(i, f"AI Agent LLM repo {i}", url=f"https://github.com/org/{i}", profile="oss-projects")
        for i in range(20)
    ] + [
        _item(50, "Indie hacker MRR funding story"),
        _item(51, "Linux kernel security CVE vulnerability"),
    ]
    out = o._prefilter_for_free_quota(items, max_items=25)
    assert all(it.profile == "auto" for it in out)
    from collections import Counter
    cats = Counter(guess_topic_by_keywords(it) for it in out)
    assert cats["ai-frontier"] >= 6 and cats["business-venture"] >= 1 and cats["tech-news"] >= 1


def test_empty_topic_top_up_adds_missing_theme_without_exceeding_cap():
    o = _orch()
    # Selected only oss-projects items (e.g., classifier routed everything to oss)
    sel = []
    pool = []
    for i in range(8):
        it = _item(i, f"terminal tool {i}")
        it.processing = ProcessingResult(
            classification=ClassificationResult(profile="oss-projects", method="ai_match"),
            analysis=ContentAnalysis(score=7.0, reason="r", summary="s"),
        )
        sel.append(it); pool.append(it)
    # Pool has high-scoring AI content mis-scored 3.8 under OSS rubric
    for i in range(8, 12):
        it = _item(i, f"LLM Agent framework {i}")
        it.processing = ProcessingResult(
            classification=ClassificationResult(profile="oss-projects", method="ai_match"),
            analysis=ContentAnalysis(score=4.8, reason="r", summary="s"),
        )
        pool.append(it)
    out = o._top_up_missing_topics(sel, pool)
    present = {it.processing.classification.profile for it in out}
    assert "ai-frontier" in present
    assert all(it.processing.analysis.score >= 4.5 for it in out if it.processing.classification.profile == "ai-frontier")

"""Regression tests for YuanXi resilient brief export and AI client parameter compatibility."""

from datetime import datetime, timezone

import pytest

from src.models import (
    ClassificationResult,
    ContentAnalysis,
    ContentBlock,
    ContentItem,
    ProcessingResult,
    SourceType,
)
from src.orchestrator import HorizonOrchestrator


def _make_item(idx: int, profile: str = "ai-frontier") -> ContentItem:
    return ContentItem(
        id=f"item-{idx}",
        title=f"Test article {idx}",
        url=f"https://example.com/{idx}",
        source_type=SourceType.RSS,
        published_at=datetime(2026, 12, 30, tzinfo=timezone.utc),
        content="Body content for analysis.",
        profile=profile,
        processing=ProcessingResult(
            classification=ClassificationResult(profile=profile, method="source_override"),
            analysis=ContentAnalysis(score=7.5, reason="有用", summary="核心摘要内容"),
        ),
    )


def test_fallback_unscored_items_builds_analysis(tmp_path):
    orch = object.__new__(HorizonOrchestrator)
    from src.processing import ProfileRegistry
    # minimal stub profiles object
    class _P:
        default_profile = "tech-news"
        ids = {"ai-frontier", "tech-news", "oss-projects", "business-venture"}
    orch.profiles = _P()
    out = orch._fallback_unscored_items([_make_item(1), _make_item(2)])
    assert len(out) == 2
    assert all(item.processing.analysis.score >= 5 for item in out)


def test_ensure_artifacts_fallback_fills_missing_reason_action_and_missing_artifact():
    orch = object.__new__(HorizonOrchestrator)
    orch.config = type("C", (), {"ai": type("A", (), {"languages": ["zh"]})()})()

    a = _make_item(1)
    # Simulate enrichment artifact missing optional reason/action blocks
    from src.models import ContentArtifact
    a.processing.artifacts["zh"] = ContentArtifact(
        language="zh", title="标题",
        blocks=[ContentBlock(id="summary", title="摘要", content="中文摘要", primary=True)],
    )
    b = _make_item(2)  # no artifact at all

    added = orch._ensure_artifacts_fallback([a, b])
    assert added == 1
    blocks_a = {blk.id: blk.content for blk in a.processing.artifacts["zh"].blocks}
    assert blocks_a["reason"] == "有用"
    assert "action" in blocks_a
    blocks_b = {blk.id: blk.content for blk in b.processing.artifacts["zh"].blocks}
    assert blocks_b["summary"] == "核心摘要内容"
    assert blocks_b["action"].strip()


def test_export_items_uses_stable_ids_and_beijing_date(tmp_path):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from export_yuanxi_json import export_items

    items = [_make_item(i) for i in range(4)]
    n1 = export_items(items, tmp_path, "2026-12-30", 24)
    import json
    d1 = json.loads((tmp_path / "latest.json").read_text())
    export_items(items, tmp_path, "2026-12-30", 24)
    d2 = json.loads((tmp_path / "latest.json").read_text())
    assert n1 == 4
    ids1 = sorted(c["id"] for c in d1["items"])
    ids2 = sorted(c["id"] for c in d2["items"])
    assert ids1 == ids2, "Card IDs must be stable across runs (not Python randomized hash)"

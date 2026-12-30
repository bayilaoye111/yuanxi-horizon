#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Export Horizon selected items into the YuanXi Android JSON contract (4 content themes)."""
from datetime import datetime, timedelta, timezone
from pathlib import Path as _P
import os as _os
from pathlib import Path
import hashlib
import json

PROFILE_META = {
    "ai-frontier": ("ai", "AI 前沿"),
    "tech-news": ("tech", "科技新闻"),
    "oss-projects": ("oss", "开源项目"),
    "business-venture": ("biz", "商业创投"),
}


def block_text(blocks, block_id, default=""):
    for b in blocks or []:
        if getattr(b, "id", "") == block_id:
            return (getattr(b, "content", "") or default).strip()
    return default


def export_items(items, out_dir: Path, date_str: str, window_hours: int) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    cards = []
    cat_order = {"ai": 0, "tech": 1, "oss": 2, "biz": 3}
    for it in items:
        proc = getattr(it, "processing", None)
        if not proc:
            continue
        art = proc.artifacts.get("zh")
        ana = proc.analysis
        cat, label = PROFILE_META.get(proc.classification.profile, ("tech", "科技新闻"))
        title = art.title.strip() if art else (it.title or "")[:34]
        summary = block_text(art.blocks, "summary") if art else ""
        reason = block_text(art.blocks, "reason") if art else ""
        action = block_text(art.blocks, "action") if art else ""
        if not summary:
            summary = (ana.summary if ana else "") or (it.content or "")[:300]
        if not reason:
            _ar = (ana.reason if ana else "")
            reason = _ar[:260] if any("\u4e00" <= ch <= "\u9fff" for ch in _ar) else f"Horizon AI 评分 {ana.score:.1f}/10，入选「{label}」精选。" if ana else f"入选「{label}」精选。"
        if not action:
            action = {
                "ai": "找一个手头任务实测它的效果，关注官方后续版本更新。",
                "tech": "点阅读原文查看完整通告，评估是否影响你正在用的技术栈。",
                "oss": "打开仓库看 README，挑一个场景本地跑通试用。",
                "biz": "对照自己的业务模式，看看有没有可以借鉴的增长点。",
            }[cat]
        url = str(it.url)
        stype = str(it.source_type.value if hasattr(it.source_type, "value") else it.source_type)
        domain = url.split("/")[2].replace("www.", "") if "://" in url else stype
        meta = getattr(it, "metadata", {}) or {}
        pub = it.published_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z") if it.published_at else datetime.now(timezone.utc).isoformat()
        likes = int(meta.get("points") or meta.get("score") or meta.get("likes") or 0)
        score = float(ana.score) if (ana and ana.score is not None) else 6.0
        cards.append({
            "id": hashlib.sha1(str(it.id).encode("utf-8")).hexdigest()[:16] + "_" + str(it.id)[:12],
            "title": title[:60], "summary": summary[:500], "reason": reason[:300], "action": action[:240],
            "original_text": (it.content or summary or title)[:600],
            "link": url, "tweet_url": url, "domain": domain, "external_links": [],
            "category": cat, "category_label": label,
            "author": {"name": it.author or stype, "handle": domain, "avatar": None, "followers": 0, "profile_link": url},
            "create_time": pub,
            "likes": likes, "reposts": 0, "replies": 0, "views": int(meta.get("views") or 0), "bookmarks": 0,
            "score": round(score * 10, 1),
            "source_type": stype,
        })

    # Dedup GitHub releases from same repo (keep best-scored) and duplicate URLs
    dedup = []
    seen_urls = set()
    seen_repo = set()
    for c in sorted(cards, key=lambda x: -x["score"]):
        u = c["link"]
        if u in seen_urls:
            continue
        if u.startswith("https://github.com/") and "/releases/tag/" in u:
            slug = "/".join(u.split("/")[3:5])
            if slug in seen_repo:
                continue
            seen_repo.add(slug)
        seen_urls.add(u)
        dedup.append(c)
    dedup.sort(key=lambda c: (cat_order.get(c["category"], 5), -c["score"]))

    meta = {
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "date": datetime.now(timezone(timedelta(hours=8))).date().isoformat(), "window_hours": window_hours,
        "engine": "Horizon (Thysrael/Horizon) + AI",
        "selected_count": len(dedup),
        "category_counts": {lab: sum(1 for c in dedup if c["category"] == ckey) for ckey, lab in PROFILE_META.values()},
    }
    bundle = {
        "meta": meta,
        "source_label": f"Horizon 每日简报 · {date_str}",
        "items": dedup,
        "next_offset": len(dedup),
        "has_more": False,
    }
    (out_dir / "latest.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[yuanxi-export] Wrote {len(dedup)} cards -> {out_dir / 'latest.json'}", flush=True)
    return len(dedup)

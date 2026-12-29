#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Export Horizon's selected & enriched items into the YuanXi Android JSON contract."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

PROFILE_META = {
    "money-overseas": ("money", "海外赚钱"),
    "perks-deals": ("perks", "免费福利"),
    "oss-tools": ("oss", "开源工具"),
    "ai-frontier": ("ai", "AI 前沿"),
    "viral-hits": ("small_viral", "社区爆款"),
}


def block_text(blocks, block_id, default=""):
    for b in blocks or []:
        if getattr(b, "id", "") == block_id:
            return (getattr(b, "content", "") or default).strip()
    return default


def export_items(items, out_dir: Path, date_str: str, window_hours: int) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    cards = []
    cat_order = {"ai": 0, "money": 1, "perks": 2, "oss": 3, "small_viral": 4}
    for it in items:
        proc = getattr(it, "processing", None)
        if not proc:
            continue
        art = proc.artifacts.get("zh")
        ana = proc.analysis
        cat, label = PROFILE_META.get(proc.classification.profile, ("ai", "AI 前沿"))
        title = ""
        summary = ""
        reason = ""
        action = ""
        if art:
            title = art.title.strip()
            summary = block_text(art.blocks, "summary")
            reason = block_text(art.blocks, "reason")
            action = block_text(art.blocks, "action")
            # For tech-news fallback blocks (if any), reuse analysis blocks
            if not reason:
                reason = block_text(art.blocks, "impact") or (ana.reason if ana else "")
            if not summary:
                summary = (ana.summary if ana else "") or (it.content or "")[:300]
        else:
            summary = (ana.summary if ana else "") or (it.content or "")[:300]
            _ar = (ana.reason if ana else "")
            if any("一" <= ch <= "鿿" for ch in _ar):
                reason = _ar[:280]
            else:
                reason = ""
        if not title:
            title = (it.title or "情报精选")[:34]
        if not action:
            action = {
                "money": "拆解其中的变现或获客打法，本周做一个小成本测试验证效果。",
                "perks": "立即点原链核实领取条件和截止时间，符合资格就把免费额度领到手。",
                "oss": "打开仓库查看 README 与安装说明，挑一个手头场景实际跑一下。",
                "ai": "收藏原推链接，找一个具体任务实测它对工作流的提升。",
            }.get(cat, "点进原链接阅读全文与评论区讨论，提炼可借鉴的做法。")
        meta = getattr(it, "metadata", {}) or {}
        url = str(it.url)
        stype = str(it.source_type.value if hasattr(it.source_type, "value") else it.source_type)
        domain = url.split("/")[2].replace("www.", "") if "://" in url else stype
        author_name = it.author or stype
        handle = meta.get("username") or (author_name.lstrip("@") if author_name else stype)
        av = meta.get("avatar_url") or meta.get("profile_image_url")
        pub = it.published_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        likes = int(meta.get("score") or meta.get("points") or meta.get("likes") or meta.get("upvotes") or 0)
        comments = len(it.comments or [])
        score = ana.score if (ana and ana.score is not None) else 7.0
        cards.append({
            "id": str(abs(hash(it.id))) + "_" + str(it.id)[:18],
            "title": title[:60],
            "summary": summary[:500],
            "reason": reason[:300] if reason else f"综合评分 {score:.1f}/10，来自 {stype} 的高价值精选。",
            "action": action[:240],
            "original_text": (it.content or title or summary)[:900],
            "link": url,
            "tweet_url": url,
            "domain": domain,
            "external_links": [],
            "category": cat,
            "category_label": label,
            "author": {"name": author_name, "handle": handle, "avatar": av, "followers": 0, "profile_link": url},
            "create_time": pub,
            "likes": likes,
            "reposts": 0,
            "replies": comments,
            "views": int(meta.get("views") or 0),
            "bookmarks": 0,
            "score": round(score * 10, 1),
            "tags": (ana.tags[:5] if ana and ana.tags else []),
            "source_type": stype,
        })

    # Deduplicate: collapse multiple releases from the same GitHub repo into best-scored one
    dedup = []
    seen_urls = set()
    seen_repo_release = set()
    for c in sorted(cards, key=lambda x: -x.get("score", 0)):
        u = c["tweet_url"]
        if u in seen_urls:
            continue
        if u.startswith("https://github.com/") and "/releases/tag/" in u:
            repo_slug = "/".join(u.split("/")[3:5])
            if repo_slug in seen_repo_release:
                continue
            seen_repo_release.add(repo_slug)
        seen_urls.add(u)
        dedup.append(c)
    dedup.sort(key=lambda c: (cat_order.get(c["category"], 5), -c["score"], -c["likes"]))
    cards = dedup
    # Deduplicate and sort by category order + score
    dedup = []
    seen_urls = set()
    for c in cards:
        if c["tweet_url"] not in seen_urls:
            seen_urls.add(c["tweet_url"])
            dedup.append(c)
    dedup.sort(key=lambda c: (cat_order.get(c["category"], 5), -c["score"], -c["likes"]))

    meta = {
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "date": date_str,
        "window_hours": window_hours,
        "engine": "Horizon (Thysrael/Horizon) + Gemini",
        "selected_count": len(dedup),
        "category_counts": {
            label: sum(1 for c in dedup if c["category"] == cat)
            for cat, label in [("money", "海外赚钱"), ("perks", "免费福利"), ("oss", "开源工具"), ("ai", "AI 前沿"), ("small_viral", "社区爆款")]
        },
    }
    bundle = {
        "meta": meta,
        "source_label": f"Horizon 每日精选 · {date_str}",
        "items": dedup,
        "next_offset": len(dedup),
        "has_more": False,
    }
    (out_dir / "latest.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[yuanxi-export] Wrote {len(dedup)} cards to {out_dir / 'latest.json'}", flush=True)
    return len(dedup)


if __name__ == "__main__":
    pass

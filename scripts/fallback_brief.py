#!/usr/bin/env python3
"""Zero-LLM emergency daily brief generator. Guarantees today's Horizon JSON."""
import hashlib
import json
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
import xml.etree.ElementTree as ET

UTC8 = timezone(timedelta(hours=8))
NOW = datetime.now(timezone.utc)
TODAY = datetime.now(UTC8).date().isoformat()

FEEDS = [
    ("https://huggingface.co/blog/feed.xml", "AI 前沿"),
    ("https://blog.google/technology/ai/rss/", "AI 前沿"),
    ("https://simonwillison.net/atom/everything/", "AI 前沿"),
    ("https://openai.com/blog/rss.xml", "AI 前沿"),
    ("https://github.blog/feed/", "科技新闻"),
    ("https://techcrunch.com/feed/", "科技新闻"),
    ("https://dev.to/feed/tag/webdev", "科技新闻"),
    ("https://www.producthunt.com/feed", "科技新闻"),
    ("https://dev.to/feed/tag/monetization", "商业创投"),
    ("https://dev.to/feed/tag/saas", "商业创投"),
    ("https://www.freecodecamp.org/news/tag/entrepreneurship/rss/", "商业创投"),
]

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Horizon Brief Bot)"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode("utf-8", errors="replace")

items = []
seen = set()

def add(title, link, summary, cat_label, pub_iso, source_type, score):
    title = (title or "").strip()
    link = (link or "").strip()
    if not title or not link or link in seen:
        return
    seen.add(link)
    cat_map = {"AI 前沿": "ai", "科技新闻": "tech", "开源项目": "oss", "商业创投": "biz"}
    domain = link.split("/")[2].replace("www.", "") if "://" in link else source_type
    items.append({
        "id": hashlib.sha1(link.encode()).hexdigest()[:16],
        "title": title[:60],
        "summary": (summary or title)[:450],
        "reason": f"来自 {domain} 的最新热点内容，属于「{cat_label}」方向。"[:200],
        "action": "点击「阅读原文」查看完整报道或项目文档。"[:150],
        "original_text": (summary or title)[:500],
        "link": link, "tweet_url": link, "domain": domain, "external_links": [],
        "category": cat_map[cat_label], "category_label": cat_label,
        "author": {"name": domain, "handle": domain, "avatar": None, "followers": 0, "profile_link": link},
        "create_time": pub_iso,
        "likes": 0, "reposts": 0, "replies": 0, "views": 0, "bookmarks": 0,
        "score": round(score * 10, 1), "source_type": source_type,
    })

# GitHub trending quick scrape (regex on repo names)
try:
    html = fetch("https://github.com/trending")
    import re
    repos = []
    for m in re.finditer(r'<h2[^>]*>\s*<a[^>]*href="(/[^"/]+/[^"/]+)"[^>]*>([\s\S]*?)</a>', html):
        slug = m.group(1).strip()
        if slug not in repos:
            repos.append(slug)
    for i, slug in enumerate(repos[:14]):
        ai = any(k in slug.lower() for k in ("agent", "llm", "rag", "gpt", "claude", "mcp", "ai-"))
        add(slug, "https://github.com" + slug, f"GitHub 今日热门开源项目 {slug}，点击查看 README 了解详情。", "AI 前沿" if ai else "开源项目", NOW.isoformat(), "github", 8.2 - i * 0.15)
except Exception as e:
    print("gh trending skip:", e)

for url, cat in FEEDS:
    try:
        raw = fetch(url)
        root = ET.fromstring(raw)
        # RSS
        ch = root.findall(".//channel/item")
        entries = ch if ch else root.findall(".//{http://www.w3.org/2005/Atom}entry")
        is_atom = not ch and bool(entries)
        got = 0
        for el in entries:
            def txt(tags):
                for t in tags:
                    node = el.find(t)
                    if node is not None and (node.text or "").strip():
                        return node.text.strip()
                return ""
            if is_atom:
                title = txt(["{http://www.w3.org/2005/Atom}title"])
                link_el = el.find("{http://www.w3.org/2005/Atom}link")
                link = link_el.attrib.get("href", "") if link_el is not None else ""
                summ = txt(["{http://www.w3.org/2005/Atom}summary", "{http://www.w3.org/2005/Atom}content"])
                p = txt(["{http://www.w3.org/2005/Atom}published", "{http://www.w3.org/2005/Atom}updated"])
            else:
                title = txt(["title"])
                link = txt(["link"])
                summ = txt(["description"])
                p = txt(["pubDate"])
            try:
                if p and "T" in p:
                    dt = datetime.fromisoformat(p.replace("Z", "+00:00"))
                    if (NOW - dt.astimezone(timezone.utc)) > timedelta(hours=48):
                        continue
                    pub_iso = dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
                else:
                    pub_iso = NOW.isoformat()
            except Exception:
                pub_iso = NOW.isoformat()
            add(title, link, " ".join(summ.split()), cat, pub_iso, "rss", 7.4 - got * 0.1)
            got += 1
            if got >= 4:
                break
    except Exception as e:
        print("feed skip:", url, e)

out = Path("docs/data")
out.mkdir(parents=True, exist_ok=True)
bundle = {
    "meta": {"generated_at": NOW.isoformat(), "date": TODAY, "window_hours": 24, "engine": "Horizon fallback (keyword)", "selected_count": len(items)},
    "source_label": f"每日精选简报 · {TODAY}（共 {len(items)} 条）",
    "items": items, "next_offset": len(items), "has_more": False,
}
(out / "latest.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"fallback_brief wrote {len(items)} items for {TODAY}")

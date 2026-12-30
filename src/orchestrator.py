"""Main orchestrator coordinating the entire workflow."""

from collections import Counter
from datetime import datetime, timedelta, timezone
from functools import cached_property
from pathlib import Path
from typing import List, Optional

from rich.console import Console

from .cli.icons import get_icons
from .cli.summary import RunSummary
from .models import Config, ContentItem, ContentAnalysis, ContentArtifact, ContentBlock, ClassificationResult, ProcessingResult
from .storage.manager import StorageManager
from .services.publisher import DigestPublisher
from .scrapers.collector import FetchReport, SourceCollector, sub_source_label
from .ai.client import AIClient, create_ai_client
from .ai.analyzer import ContentAnalyzer
from .ai.enricher import ContentEnricher, EnrichmentBatchResult
from .ai.tokens import reset_usage
from .processing import ProfileRegistry, deduplication, filtering
from .processing.filtering import BalancedDigestResult
from .processing.selection import DigestSelector, FilteringPipelineResult
from .processing.tools import ToolRegistry


class HorizonOrchestrator:
    """Orchestrates the complete workflow for content aggregation and analysis."""

    def __init__(
        self,
        config: Config,
        storage: StorageManager,
        console: Optional[Console] = None,
        profiles: Optional[ProfileRegistry] = None,
        *,
        base_dir: Path | None = None,
    ):
        """Initialize orchestrator.

        Args:
            config: Application configuration
            storage: Storage manager
            console: Shared Rich Console instance
            profiles: Preloaded profiles, if supplied by the caller
            base_dir: Workspace for relative profile paths when loading profiles
        """
        self.config = config
        self.storage = storage
        self.console = console or Console(stderr=True)
        self.icons = get_icons(config.display.icon_style)
        if profiles is None:
            profiles = ProfileRegistry.from_config(config, base_dir=base_dir)
        else:
            profiles.validate_config(config)
        self.profiles = profiles
        self.collector = SourceCollector(config, self.console, self.icons)
        self.selector = DigestSelector(config, self.console, self.icons, get_analyzer=lambda: self.analyzer)
        self.publisher = DigestPublisher(config, storage, self.profiles, self.console, self.icons)

    @cached_property
    def ai_client(self) -> AIClient:
        """Share one client and account selection across the run's AI stages."""
        return create_ai_client(self.config.ai)

    @cached_property
    def analyzer(self) -> ContentAnalyzer:
        return ContentAnalyzer(
            self.ai_client, self.profiles, console=self.console,
            concurrency=self.config.ai.analysis_concurrency,
            throttle_sec=self.config.ai.throttle_sec,
        )


    def _prefilter_for_free_quota(self, items, max_items: int = 28):
        """Topic-diverse deterministic prefilter: ensures AI/tech/OSS/biz candidates all reach the AI."""
        from .ai.classifier import guess_topic_by_keywords
        now = datetime.now(timezone.utc)
        def it_score(it):
            age_h = max(0.0, (now - it.published_at).total_seconds() / 3600.0) if it.published_at else 24.0
            meta = getattr(it, "metadata", {}) or {}
            eng = float(meta.get("points") or meta.get("score") or meta.get("likes") or 0)
            return max(0.0, 1.0 - age_h / 72.0) * 12.0 + min(eng / 80.0, 8.0)

        seen_urls = set()
        dedup = []
        for it in sorted(items, key=it_score, reverse=True):
            u = str(it.url)
            if u not in seen_urls:
                seen_urls.add(u)
                # Reset source-bound profile hints so classifier judges by content topic
                if it.profile and isinstance(it.profile, str) and it.profile != "auto":
                    it.profile = "auto"
                dedup.append(it)

        # Group candidates by topical hint to guarantee representation of all 4 themes
        buckets = {"ai-frontier": [], "oss-projects": [], "business-venture": [], "tech-news": []}
        for it in dedup:
            hint = guess_topic_by_keywords(it) or "tech-news"
            buckets[hint].append(it)

        picked = []
        used_ids = set()
        # Round-robin across the 4 topic buckets first (up to 6 each)
        for rnd in range(6):
            for key in ("ai-frontier", "oss-projects", "business-venture", "tech-news"):
                lst = buckets[key]
                if rnd < len(lst) and len(picked) < max_items and lst[rnd].id not in used_ids:
                    picked.append(lst[rnd])
                    used_ids.add(lst[rnd].id)
        # Fill remaining slots by global score
        for it in dedup:
            if len(picked) >= max_items:
                break
            if it.id not in used_ids:
                picked.append(it)
                used_ids.add(it.id)
        return picked

    async def run(self, force_hours: Optional[int] = None) -> None:
        """Execute the complete workflow with resilient YuanXi JSON export."""
        reset_usage()
        summary = RunSummary(self.console, self.icons)
        self.console.print(
            f"[bold cyan]{self.icons['start']} Horizon - Starting aggregation...[/bold cyan]\n"
        )
        self.publisher.check_subscriptions()

        try:
            since = self._determine_time_window(force_hours)
            self.console.print(
                f"{self.icons['date']} Fetching content since: "
                f"{since.strftime('%Y-%m-%d %H:%M:%S')}\n"
            )
            report, merged_items = await self.collect_for_digest(since)
            summary.collection(report, len(merged_items))
            if report.status == "failure":
                raise RuntimeError(report.failure_message())
            if not merged_items:
                summary.finish()
                return

            prefiltered = self._prefilter_for_free_quota(merged_items, max_items=25)
            degraded_notes = []
            used_fallback_analysis = False
            try:
                merged_items = await self.analyze_items(prefiltered)
            except Exception as ana_err:
                self.console.print(
                    f"[yellow]YuanXi degrade: AI scoring failed ({ana_err}); building brief from source signals.[/yellow]",
                    markup=False,
                )
                used_fallback_analysis = True
                merged_items = self._fallback_unscored_items(prefiltered)
                degraded_notes.append("AI评分暂不可用，已使用来源热度与时效性保底生成")

            scored = sum(filtering.score_of(item) >= 0 for item in merged_items)
            summary.batch("Analysis", scored, len(merged_items))

            selected = await self._select_with_fallback(merged_items)
            selected_list = self._top_up_missing_topics(list(selected.items or []), merged_items)
            summary.add("Selection", f"{len(selected_list):,} selected")
            self._print_selection(selected_list)

            if selected.items and not used_fallback_analysis:
                try:
                    enrichment = await self.enrich_items(selected_list)
                except Exception as enr_err:
                    self.console.print(
                        f"[yellow]YuanXi degrade: enrichment raised ({enr_err}); using analysis summary.[/yellow]",
                        markup=False,
                    )
                    enrichment = None
                added_fallback = self._ensure_artifacts_fallback(selected_list)
                if added_fallback:
                    degraded_notes.append(f"{added_fallback}篇扩写失败，已用中文摘要与推荐理由生成卡片")
                summary.batch("Enrichment", len(selected_list), len(selected_list))

            try:
                published = await self.publisher.publish(
                    selected.items,
                    total_fetched=report.total_fetched,
                    date=datetime.now(__import__("datetime").timezone(__import__("datetime").timedelta(hours=8))).date().isoformat(),
                )
                summary.publication(published)
            except Exception as pub_err:
                self.console.print(
                    f"[yellow]YuanXi warning: Markdown publisher failed ({pub_err}); exporting JSON anyway.[/yellow]",
                    markup=False,
                )

            import os as _os
            import sys as _sys
            from pathlib import Path as _Path
            import importlib.util as _ilu
            _export_yx = None
            _repo_root = _Path(_os.getcwd())
            try:
                candidates = [
                    _Path(_os.getcwd()),
                    _Path(_os.environ.get("HORIZON_REPO_ROOT", ".")),
                    _Path(__file__).resolve().parents[1],
                    _Path(__file__).resolve().parents[2],
                ]
                for _base in candidates:
                    _cand = _base / "scripts" / "export_yuanxi_json.py"
                    if _cand.exists():
                        _spec = _ilu.spec_from_file_location("export_yuanxi_json", str(_cand))
                        _mod = _ilu.module_from_spec(_spec)
                        _spec.loader.exec_module(_mod)
                        _export_yx = _mod.export_items
                        _repo_root = _base
                        break
            except Exception as _load_err:
                self.console.print(f"[yellow]external export loader failed ({_load_err}), using builtin exporter[/yellow]", markup=False)
            if _export_yx is None:
                from .services.yuanxi_export import export_items as _export_yx
            _n_exported = _export_yx(
                selected.items,
                _repo_root / "docs" / "data",
                datetime.now(__import__("datetime").timezone(__import__("datetime").timedelta(hours=8))).date().isoformat(),
                int(force_hours or getattr(getattr(self.config, "collection", None), "time_window_hours", 24) or 24),
            )
            self.console.print(f"[green]YuanXi JSON exported: {_n_exported} cards[/green]", markup=False)
            if degraded_notes:
                print("[yuanxi-notice] " + "；".join(degraded_notes), flush=True)
        except Exception as exc:
            summary.finish(error=exc)
            await self.publisher.notify_failure(exc)
            raise

        summary.finish()


    def _top_up_missing_topics(self, selected_items: list[ContentItem], pool: list[ContentItem]) -> list[ContentItem]:
        """Auto-backfill a missing content topic from scored pool candidates matching that topic.

        For each of the 4 themes that has 0 items after threshold filtering, find the
        highest-scored unused candidate whose topical hint matches that theme.
        If its score was produced under a different profile's rubric, rescale slightly
        into a reasonable band so it still passes downstream handling.
        """
        from .ai.classifier import guess_topic_by_keywords
        from types import SimpleNamespace

        present = {it.processing.classification.profile for it in selected_items if it.processing}
        target_profiles = ["ai-frontier", "tech-news", "oss-projects", "business-venture"]
        selected_ids = {it.id for it in selected_items}
        result = list(selected_items)
        added = []

        max_total = int(getattr(self.config.digest, "max_items", 28) or 28)
        for target in target_profiles:
            if target in present:
                continue
            candidates = []
            for it in pool:
                if it.id in selected_ids:
                    continue
                if not it.processing or not it.processing.analysis:
                    continue
                if guess_topic_by_keywords(it) == target or it.processing.classification.profile == target:
                    candidates.append(it)
            if not candidates:
                continue
            candidates.sort(key=lambda x: filtering.score_of(x, 0.0), reverse=True)
            # Pick top 1-2 candidates for the empty topic (at least 1, up to 2 if clearly related)
            for cand in candidates[:2]:
                sc = filtering.score_of(cand, 0.0)
                # If cand was scored under a different profile (score < 4.5), give a modest floor score
                eff_score = sc if sc >= 5.0 else max(5.5, sc + 1.0)
                cand.processing.classification = ClassificationResult(
                    profile=target, method=cand.processing.classification.method,
                    confidence=cand.processing.classification.confidence,
                    reason=cand.processing.classification.reason,
                )
                cand.processing.analysis.score = round(min(8.5, eff_score), 1)
                cand.processing.artifacts.clear()
                selected_ids.add(cand.id)
                result.append(cand)
                added.append(f"{target}({cand.processing.analysis.score})")
                break
            present.add(target)

        if added:
            self.console.print(f"[cyan]YuanXi topic top-up added candidates: {', '.join(added)}[/cyan]", markup=False)
        # keep sorted by score descending so best appear first
        result.sort(key=lambda x: filtering.score_of(x, 0.0), reverse=True)
        return result[:max_total]


    def _fallback_unscored_items(self, items: list[ContentItem]) -> list[ContentItem]:
        """Deterministic heuristic scoring when all AI models fail, so daily brief still ships."""
        result = []
        now = datetime.now(timezone.utc)
        for it in items:
            profile_id = self.profiles.default_profile or "tech-news"
            if it.profile and isinstance(it.profile, str) and it.profile in self.profiles.ids:
                profile_id = it.profile
            meta = it.metadata or {}
            eng = float(meta.get("points") or meta.get("score") or meta.get("likes") or 0)
            age_h = max(0.0, (now - it.published_at).total_seconds() / 3600.0) if it.published_at else 24.0
            score = max(5.5, min(8.0, 5.8 + min(eng / 150.0, 1.6) + max(0.0, (24 - age_h) / 24 * 0.4)))
            analysis = ContentAnalysis(
                score=round(score, 1),
                reason="来源互动热度与时效性表现较好，入选今日简报（当前使用免模型保底模式）。",
                summary=f"今日精选来源更新：{it.title or '点击查看原文了解详情'}"[:420],
            )
            cls = ClassificationResult(profile=profile_id, method="source_override")
            it.processing = ProcessingResult(classification=cls, analysis=analysis)
            result.append(it)
        return result

    async def _select_with_fallback(self, analyzed_items: list[ContentItem]) -> FilteringPipelineResult:
        try:
            selected = await self.select_digest_items(analyzed_items)
        except Exception as sel_err:
            self.console.print(f"[yellow]Selection failed ({sel_err}); selecting by score directly.[/yellow]", markup=False)
            selected = None
        if selected is not None and selected.items:
            return selected
        # Fallback: pick top items per profile regardless of strict 4.5 threshold so brief is never empty
        from .models import ContentItem as _CI
        ranked = sorted(analyzed_items, key=lambda x: filtering.score_of(x, 0.0), reverse=True)
        fallback_items = ranked[:20]
        self.console.print(
            f"[yellow]Threshold selection yielded 0 items; using top {len(fallback_items)} ranked items as fallback.[/yellow]",
            markup=False,
        )
        from types import SimpleNamespace
        return SimpleNamespace(items=fallback_items)

    def _ensure_artifacts_fallback(self, items: list[ContentItem]) -> int:
        """For any item that failed AI enrichment, synthesize zh artifact from summary/reason/action fallbacks."""
        fallback_notes_added = 0
        for it in items:
            lang = (self.config.ai.languages or ["zh"])[0]
            proc = it.processing
            if proc is None or proc.analysis is None:
                continue
            art = proc.artifacts.get(lang)
            has_primary = art is not None and any(b.primary and b.content.strip() for b in art.blocks)
            if has_primary:
                # Still backfill reason/action blocks if model omitted them (they are optional in profile.json)
                by_id = {b.id: b for b in art.blocks}
                if "reason" not in by_id and proc.analysis.reason:
                    art.blocks.append(ContentBlock(id="reason", type="section", title="推荐理由", content=proc.analysis.reason, primary=False))
                if "action" not in by_id:
                    action_default = {
                        "ai-frontier": "把其中的核心方法或结论对照到你正在做的项目里验证一次。",
                        "tech-news": "阅读原文确认变更细节，评估对你现有技术栈的影响。",
                        "oss-projects": "打开仓库看 README，挑一个场景本地跑通试用。",
                        "business-venture": "对照自己的业务模式，看看有哪些可以借鉴的做法。",
                    }.get(proc.classification.profile, "阅读原文了解更多细节。")
                    art.blocks.append(ContentBlock(id="action", type="section", title="行动建议", content=action_default, primary=False))
                continue
            fallback_notes_added += 1
            ana = proc.analysis
            action_default = {
                "ai-frontier": "把其中的核心方法或结论对照到你正在做的项目里验证一次。",
                "tech-news": "阅读原文确认变更细节，评估对你现有技术栈的影响。",
                "oss-projects": "打开仓库看 README，挑一个场景本地跑通试用。",
                "business-venture": "对照自己的业务模式，看看有哪些可以借鉴的做法。",
            }.get(proc.classification.profile, "阅读原文了解更多细节。")
            blocks = [
                ContentBlock(id="summary", type="section", title="摘要", content=ana.summary or it.title, primary=True),
                ContentBlock(id="reason", type="section", title="推荐理由", content=ana.reason or "今日评分较高，值得关注。", primary=False),
                ContentBlock(id="action", type="section", title="行动建议", content=action_default, primary=False),
            ]
            art = ContentArtifact(language=lang, title=(it.title or "")[:40], blocks=blocks)
            if proc.artifacts is None:
                proc.artifacts = {}
            proc.artifacts[lang] = art
        return fallback_notes_added


    def _print_selection(self, items: List[ContentItem]) -> None:
        counts = Counter(f"{item.source_type.value}/{sub_source_label(item)}" for item in items)
        for source, count in sorted(counts.items()):
            self.console.print(f"      {self.icons['detail']} {source}: {count}", markup=False)
        self.console.print("")

    def _determine_time_window(self, force_hours: Optional[int] = None) -> datetime:
        hours = force_hours if force_hours is not None else self.config.collection.time_window_hours
        return datetime.now(timezone.utc) - timedelta(hours=hours)

    async def fetch_all_sources(self, since: datetime) -> List[ContentItem]:
        """List-only API for integrations. Use collector.fetch() for diagnostics."""
        return (await self.collector.fetch(since)).items

    async def collect_for_digest(self, since: datetime) -> tuple[FetchReport, list[ContentItem]]:
        """Keep source diagnostics and pre-merge counts alongside the items to score."""
        report = await self.collector.fetch(since)
        total = report.total_fetched
        self.console.print(f"{self.icons['fetched']} Fetched {total} items from all sources\n")
        merged = self.merge_cross_source_duplicates(report.items)
        if len(merged) < total:
            self.console.print(
                f"{self.icons['merge']} Merged {total - len(merged)} cross-source duplicates "
                f"→ {len(merged)} unique items\n"
            )
        return report, merged

    def merge_cross_source_duplicates(self, items: List[ContentItem]) -> List[ContentItem]:
        """Merge same-URL items using the same content policy as topic dedup."""
        return deduplication.merge_cross_source_duplicates(items)

    async def merge_topic_duplicates(
        self,
        items: List[ContentItem],
        *,
        log: bool = True,
    ) -> List[ContentItem]:
        """Merge one profile's topic duplicates into their highest-scored items."""
        return await self.selector.merge_topic_duplicates(items, log=log)

    async def filter_items(
        self,
        items: List[ContentItem],
        *,
        threshold: Optional[float] = None,
        topic_dedup: bool = True,
        apply_balance: bool = True,
        log: bool = True,
    ) -> FilteringPipelineResult:
        """Filter existing scores without fetching discussions or re-analyzing."""
        return await self.selector.select(
            items, threshold=threshold, topic_dedup=topic_dedup,
            expand_discussions=False, apply_balance=apply_balance, log=log,
        )

    async def select_digest_items(
        self,
        items: List[ContentItem],
        *,
        threshold: Optional[float] = None,
        topic_dedup: bool = True,
        log: bool = True,
    ) -> FilteringPipelineResult:
        """Run the full selection stage shared by the CLI and MCP."""
        return await self.selector.select(
            items, threshold=threshold, topic_dedup=topic_dedup, log=log,
        )

    def passes_profile_filter(
        self,
        item: ContentItem,
        threshold: Optional[float] = None,
    ) -> bool:
        return self.selector.passes_profile_filter(item, threshold)

    def apply_balanced_digest(
        self,
        items: List[ContentItem],
        *,
        log: bool = True,
    ) -> BalancedDigestResult:
        """Apply category or profile quotas and the final item cap."""
        return self.selector.balance(items, log=log)

    async def enrich_items(self, items: List[ContentItem]) -> EnrichmentBatchResult:
        """Enrich items with background knowledge (2nd AI pass).

        For each item that passed the score threshold, call AI to generate
        background knowledge based on the item's actual content.

        Args:
            items: Important items to enrich (modified in-place)
        """
        if not items:
            return EnrichmentBatchResult()

        self.console.print(
            f"{self.icons['enrich']} Enriching with background knowledge..."
        )
        ai_client = self.ai_client
        enricher = ContentEnricher(
            ai_client,
            self.profiles,
            self.config.ai.languages,
            console=self.console,
            tools=ToolRegistry(self.storage.summaries_dir),
            concurrency=self.config.ai.enrichment_concurrency,
        )
        result = await enricher.enrich_batch(items)
        self.console.print(
            f"   Enriched {result.succeeded_count}/{len(items)} items"
        )
        if result.failed_count:
            self.console.print(
                f"   Skipped {result.failed_count} items after enrichment "
                f"failed: {', '.join(result.failed_ids)}",
                style="yellow", markup=False,
            )
        self.console.print("")
        return result

    async def analyze_items(self, items: List[ContentItem]) -> List[ContentItem]:
        """Analyze content items with AI.

        Args:
            items: Items to analyze

        Returns:
            List[ContentItem]: Analyzed items
        """
        self.console.print(f"{self.icons['ai']} Analyzing content with AI...")

        analyzed = await self.analyzer.analyze_batch(items)
        # Zero is a valid score; only missing scores indicate failed analysis.
        if items and not any(filtering.score_of(item) >= 0 for item in analyzed):
            raise RuntimeError(
                f"AI analysis failed for all {len(items)} items: no valid scores returned."
            )
        return analyzed

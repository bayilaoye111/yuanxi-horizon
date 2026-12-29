"""Main orchestrator coordinating the entire workflow."""

from collections import Counter
from datetime import datetime, timedelta, timezone
from functools import cached_property
from pathlib import Path
from typing import List, Optional

from rich.console import Console

from .cli.icons import get_icons
from .cli.summary import RunSummary
from .models import Config, ContentItem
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


    def _prefilter_for_free_quota(self, items, max_items: int = 30):
        """Deterministic zero-LLM prefilter: balanced candidates per configured target profile."""
        target_profiles = ["ai-frontier", "oss-tools", "money-overseas", "perks-deals", "viral-hits"]
        buckets = {p: [] for p in target_profiles}
        other = []
        seen_urls = set()
        now = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)

        def it_score(it):
            age_h = max(0.0, (now - it.published_at).total_seconds() / 3600.0)
            meta = getattr(it, "metadata", {}) or {}
            eng = float(meta.get("points") or meta.get("score") or meta.get("likes") or 0)
            return max(0.0, 1.0 - age_h / 96.0) * 10.0 + min(eng / 80.0, 8.0)

        for it in sorted(items, key=it_score, reverse=True):
            u = str(it.url)
            if u in seen_urls:
                continue
            seen_urls.add(u)
            prof = getattr(it, "profile", None)
            pid = getattr(prof, "profile_id", None) or getattr(prof, "id", None)
            if pid is None and hasattr(prof, "profile"):
                pid = prof.profile
            if pid in buckets:
                buckets[pid].append(it)
            else:
                other.append(it)

        picked = []
        seen_ids = set()
        per_cap = max(5, max_items // 5)
        # First guarantee each profile up to per_cap items
        for p in target_profiles:
            for cand in buckets[p][:per_cap]:
                if cand.id not in seen_ids:
                    picked.append(cand)
                    seen_ids.add(cand.id)
        # Top up remaining slots with high-scoring leftover items
        for cand in sorted(buckets.values().__iter__().__length_hint__() and [x for lst in buckets.values() for x in lst] + other, key=it_score, reverse=True):
            if len(picked) >= max_items:
                break
            if cand.id not in seen_ids:
                picked.append(cand)
                seen_ids.add(cand.id)
        picked = picked[:max_items]
        self.console.print(f"[yuanxi] Balanced prefilter -> {len(picked)} candidates ({ {p: sum(1 for c in picked if getattr(c,'id') in [b.id for b in buckets[p]])} for p in target_profiles})", markup=False)
        return picked

    async def run(self, force_hours: Optional[int] = None) -> None:
        """Execute the complete workflow.

        Args:
            force_hours: Hours already returned by collection_hours(). This
                method does not check the window again.
        """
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

            # YuanXi free-tier quota guard: pre-select <= 30 recent high-signal items before AI analysis
            merged_items = self._prefilter_for_free_quota(merged_items, max_items=25)
            analyzed_items = await self.analyze_items(merged_items)
            scored = sum(filtering.score_of(item) >= 0 for item in analyzed_items)
            summary.batch("Analysis", scored, len(merged_items))

            selected = await self.select_digest_items(analyzed_items)
            summary.add("Selection", f"{len(selected.items):,} selected")
            self._print_selection(selected.items)
            enrichment = await self.enrich_items(selected.items)
            summary.batch("Enrichment", enrichment.succeeded_count, len(selected.items))
            if enrichment.status == "failure":
                raise RuntimeError(
                    f"Enrichment failed for all {len(selected.items)} selected items: "
                    + ", ".join(enrichment.failed_ids)
                )

            published = await self.publisher.publish(
                selected.items,
                total_fetched=report.total_fetched,
                date=datetime.now(timezone.utc).date().isoformat(),
            )
            try:
                import sys as _sys
                from pathlib import Path as _Path
                _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "scripts"))
                from export_yuanxi_json import export_items as _export_yx
                _export_yx(
                    selected.items,
                    _Path(__file__).resolve().parents[1] / "docs" / "data",
                    datetime.now(timezone.utc).date().isoformat(),
                    int(getattr(getattr(self.config, "collection", None), "time_window_hours", 24) or 24),
                )
            except Exception as _yx_err:
                print(f"[yuanxi-export] warning: {_yx_err}", flush=True)
            summary.publication(published)
        except Exception as exc:
            summary.finish(error=exc)
            await self.publisher.notify_failure(exc)
            raise

        summary.finish()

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

"""Resolve processing profiles for fetched content."""

import logging

from pydantic import BaseModel, Field, ValidationError

from .client import AIClient
from .errors import AIProviderUnavailableError
from .prompting.classification import (
    classification_system_prompt,
    classification_user_prompt,
)
from .utils import parse_json_response
from ..models import ClassificationResult, ContentItem, ProcessingResult
from ..processing.profiles import LoadedProfile, ProfileRegistry

logger = logging.getLogger(__name__)


import re as _re

_AI_HINT = _re.compile(
    r"(\bllm\b|\brag\b|\bagents?\b|\bgpt\b|\bclaude\b|\bgemini\b|\bopenai\b|\banthropic\b|"
    r"\btransformers?\b|\bdiffusion\b|\bmultimodal\b|\bfine-?tun\w*|\bvector\s+database\b|"
    r"\bprompt(?:ing)?\s+engineering\b|\blangchain\b|\blanggraph\b|\bollama\b|\bembedding\w*|"
    r"\bmodel\s+(?:training|inference|context|reasoning)\b|人工智能|大模型|智能体|大语言模型|提示词|机器学习|深度学习)",
    _re.IGNORECASE,
)
_BIZ_HINT = _re.compile(
    r"(\bmrr\b|\barr\b|\braise[ds]?\s+\$|\bfunding\b|\bacquisition\b|\bfintech\b|"
    r"\brevenue\b|\bpricing\b|\bmonetiz\w*|融资|并购|商业模式|营收|变现|独立开发.*收入)",
    _re.IGNORECASE,
)
_OSS_HINT = _re.compile(
    r"(github\.com/|开源|open[- ]source|\bcli\b|\btui\b|self-?host\w*)", _re.IGNORECASE
)


def guess_topic_by_keywords(item: ContentItem) -> str | None:
    """Deterministic local topic hint from title/content (no LLM)."""
    text = f"{item.title or ''}\n{(item.content or '')[:1200]}\n{item.url or ''}"
    if _AI_HINT.search(text):
        return "ai-frontier"
    if _BIZ_HINT.search(text):
        return "business-venture"
    if _OSS_HINT.search(text):
        return "oss-projects"
    if _re.search(r"(\bsecurity\b|\bvulnerabilit\w*|\bCVE-\d+|\bmalware\b|漏洞|安全|内核|linux|芯片|processor)", text, _re.IGNORECASE):
        return "tech-news"
    return None



class ClassificationResponse(BaseModel):
    profile: str
    confidence: float = Field(ge=0, le=1)
    reason: str


class ContentClassifier:
    """Choose a profile from explicit source configuration or AI matching."""

    def __init__(self, client: AIClient, profiles: ProfileRegistry):
        self.client = client
        self.profiles = profiles

    async def resolve(self, item: ContentItem) -> LoadedProfile:
        if isinstance(item.profile, list):
            candidate_ids = self.profiles.candidate_ids(item.profile)
            requested_id = None
        else:
            candidate_ids = None
            requested_id = (item.profile or "auto").strip()
        if (
            item.processing
            and item.processing.classification.method == "ai_match"
            and (
                requested_id == "auto"
                or requested_id == item.processing.classification.profile
                or (
                    candidate_ids is not None
                    and item.processing.classification.profile in candidate_ids
                )
            )
        ):
            return self.profiles.get(item.processing.classification.profile)
        if requested_id and requested_id != "auto":
            profile = self.profiles.get(requested_id)
            classification = ClassificationResult(
                profile=profile.id,
                method="source_override",
            )
            if item.processing is None:
                item.processing = ProcessingResult(classification=classification)
            else:
                profile_changed = item.processing.classification.profile != profile.id
                item.processing.classification = classification
                if profile_changed:
                    item.processing.analysis = None
                    item.processing.artifacts.clear()
            return profile

        try:
            result = await self._classify(item, candidate_ids)
            profile = self.profiles.get(result.profile)
            classification = ClassificationResult(
                profile=profile.id,
                method="ai_match",
                confidence=result.confidence,
                reason=result.reason,
            )
        except AIProviderUnavailableError:
            raise
        except Exception as exc:
            fallback_id = (
                self.profiles.default_profile
                if candidate_ids is None
                or self.profiles.default_profile in candidate_ids
                else candidate_ids[0]
            )
            logger.warning(
                "Could not classify %s; using %s: %s",
                item.id,
                fallback_id,
                exc,
            )
            profile = self.profiles.get(fallback_id)
            classification = ClassificationResult(
                profile=profile.id,
                method="ai_match",
                confidence=0,
                reason=f"Classification failed; used fallback profile {profile.id}: {exc}",
            )

        # Guard against source-form bias (e.g. AI GitHub repos landing in oss-projects)
        hint = guess_topic_by_keywords(item)
        if hint and hint in self.profiles.ids and classification.profile != hint:
            title_text = item.title or ""
            strong_title_ai = hint == "ai-frontier" and _re.search(
                r"(\bllm\b|\brag\b|\bagent\w*|\bgpt\b|\bclaude\b|智能体|大模型)", title_text, _re.IGNORECASE
            )
            if strong_title_ai or (classification.confidence < 0.75 and hint != "oss-projects"):
                logger.info("Topic keyword guard: reassigning %s from %s to %s", item.id, classification.profile, hint)
                classification = ClassificationResult(
                    profile=hint, method="ai_match",
                    confidence=max(classification.confidence, 0.8),
                    reason=f"{classification.reason} (content topic match: {hint})",
                )
                profile = self.profiles.get(hint)

        item.processing = ProcessingResult(classification=classification)
        return profile

    async def _classify(
        self,
        item: ContentItem,
        candidate_ids: tuple[str, ...] | None = None,
    ) -> ClassificationResponse:
        response = await self.client.complete(
            system=classification_system_prompt(),
            user=classification_user_prompt(item, self.profiles, candidate_ids),
        )
        parsed = parse_json_response(response)
        if not isinstance(parsed, dict):
            raise ValueError("classifier did not return an object")
        try:
            result = ClassificationResponse.model_validate(parsed)
        except ValidationError as exc:
            raise ValueError("invalid classifier response") from exc
        allowed_ids = set(candidate_ids) if candidate_ids is not None else self.profiles.ids
        if result.profile not in allowed_ids:
            raise ValueError(
                f"classifier selected profile outside the allowed catalog: {result.profile}"
            )
        return result

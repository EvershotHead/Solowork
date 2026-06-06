"""HybridSearchService – combine keyword and semantic search results."""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.services.search.keyword_search import KeywordSearchService
from app.services.search.semantic_search import SemanticSearchService

logger = logging.getLogger(__name__)


class HybridSearchService:
    """Hybrid search combining keyword and semantic results with configurable weights."""

    def __init__(
        self,
        session: Session,
        keyword_service: KeywordSearchService,
        semantic_service: SemanticSearchService,
    ) -> None:
        self.session = session
        self.keyword_service = keyword_service
        self.semantic_service = semantic_service

        # Configurable weights
        self.keyword_weight: float = 0.45
        self.semantic_weight: float = 0.40
        self.title_boost_weight: float = 0.10
        self.recency_weight: float = 0.05

    def search(
        self,
        query: str,
        document_types: list[str] | None = None,
        source_ids: list[str] | None = None,
        entity_types: list[str] | None = None,
        date_from: Any = None,
        date_to: Any = None,
        top_k: int = 20,
    ) -> dict[str, Any]:
        """Hybrid search combining keyword and semantic results.

        1. Run keyword search
        2. Run semantic search
        3. Merge results by document_id + chunk_id
        4. Compute final score:
           final = keyword_weight * keyword_score
                 + semantic_weight * semantic_score
                 + title_boost * (1.0 if title matches)
                 + recency_weight * recency_score
        5. Sort by final score
        6. Return top_k

        Returns SearchResponse dict.
        """
        warnings: list[str] = []

        # Run both searches
        try:
            keyword_results = self.keyword_service.search(
                query=query,
                document_types=document_types,
                source_ids=source_ids,
                date_from=date_from,
                date_to=date_to,
                top_k=top_k * 2,  # Fetch more for better merging
            )
        except Exception as exc:
            logger.warning("Keyword search failed: %s", exc)
            keyword_results = []
            warnings.append(f"关键词搜索出错：{exc}")

        try:
            semantic_results = self.semantic_service.search(
                query=query,
                document_types=document_types,
                source_ids=source_ids,
                date_from=date_from,
                date_to=date_to,
                top_k=top_k * 2,
            )
        except Exception as exc:
            logger.warning("Semantic search failed: %s", exc)
            semantic_results = []
            warnings.append(f"语义搜索出错：{exc}")

        # Merge results
        merged = self._merge_results(keyword_results, semantic_results)

        # Compute final scores
        query_lower = query.lower()
        for item in merged.values():
            keyword_score = item.get("keyword_score", 0.0)
            semantic_score = item.get("semantic_score", 0.0)

            # Title boost
            title = item.get("title", "") or ""
            title_boost = 1.0 if query_lower in title.lower() else 0.0

            # Recency score
            publish_date = item.get("publish_date")
            recency_score = self._compute_recency_score(publish_date)

            # Final weighted score
            item["score"] = (
                self.keyword_weight * keyword_score
                + self.semantic_weight * semantic_score
                + self.title_boost_weight * title_boost
                + self.recency_weight * recency_score
            )

        # Sort by final score
        sorted_results = sorted(
            merged.values(),
            key=lambda x: x["score"],
            reverse=True,
        )

        # Clean up internal fields from output
        final_results: list[dict[str, Any]] = []
        for item in sorted_results[:top_k]:
            result = {
                "document_id": item.get("document_id"),
                "version_id": item.get("version_id"),
                "chunk_id": item.get("chunk_id"),
                "evidence_id": item.get("evidence_id"),
                "title": item.get("title", ""),
                "document_type": item.get("document_type", ""),
                "source_name": item.get("source_name"),
                "publish_date": item.get("publish_date"),
                "score": round(item["score"], 4),
                "snippet": item.get("snippet", ""),
                "page_number": item.get("page_number"),
                "section_title": item.get("section_title"),
                "source_url": item.get("source_url"),
            }
            final_results.append(result)

        return {
            "query": query,
            "mode": "hybrid",
            "total": len(final_results),
            "results": final_results,
            "warnings": warnings,
        }

    # ── Internal helpers ────────────────────────────────────────────────────

    @staticmethod
    def _compute_recency_score(publish_date: Any) -> float:
        """Score based on recency. More recent = higher score.

        Scale: 0.0 (very old) to 1.0 (today).
        Uses a 5-year window for the decay calculation.
        """
        if publish_date is None:
            return 0.5  # Neutral score for unknown dates

        try:
            if isinstance(publish_date, datetime):
                pub_dt = publish_date.date() if publish_date.tzinfo else publish_date
            elif isinstance(publish_date, date):
                pub_dt = publish_date
            else:
                return 0.5

            today = date.today()
            delta_days = (today - pub_dt).days

            # 5-year window: score decays from 1.0 to 0.0
            max_days = 5 * 365
            if delta_days <= 0:
                return 1.0
            if delta_days >= max_days:
                return 0.0

            return 1.0 - (delta_days / max_days)
        except (TypeError, ValueError):
            return 0.5

    @staticmethod
    def _merge_results(
        keyword_results: list[dict[str, Any]],
        semantic_results: list[dict[str, Any]],
    ) -> dict[str, dict[str, Any]]:
        """Merge keyword and semantic results by chunk_id (or document_id as fallback)."""
        merged: dict[str, dict[str, Any]] = {}

        for item in keyword_results:
            # Use chunk_id as primary key, fall back to document_id
            raw_key = item.get("chunk_id") or item.get("document_id")
            key: str = str(raw_key) if raw_key is not None else str(id(item))
            if key not in merged:
                merged[key] = dict(item)
            merged[key]["keyword_score"] = item.get("score", 0.0)
            # Keep the higher score snippet
            if not merged[key].get("snippet"):
                merged[key]["snippet"] = item.get("snippet", "")

        for item in semantic_results:
            raw_key = item.get("chunk_id") or item.get("document_id")
            key = str(raw_key) if raw_key is not None else str(id(item))
            if key not in merged:
                merged[key] = dict(item)
            merged[key]["semantic_score"] = item.get("score", 0.0)
            # Prefer semantic snippet if keyword didn't provide one
            if not merged[key].get("snippet") and item.get("snippet"):
                merged[key]["snippet"] = item.get("snippet", "")

        # Ensure all items have both scores
        for item in merged.values():
            item.setdefault("keyword_score", 0.0)
            item.setdefault("semantic_score", 0.0)

        return merged

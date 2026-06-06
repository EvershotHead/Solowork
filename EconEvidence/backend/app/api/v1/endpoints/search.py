"""Search endpoints – keyword, semantic, and hybrid search."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import SearchFailedError
from app.schemas.search import (
    SearchRequest,
    SearchResponse,
    SearchResultItem,
    SearchSuggestion,
)
from app.services.search.hybrid_search import HybridSearchService
from app.services.search.keyword_search import KeywordSearchService
from app.services.search.semantic_search import SemanticSearchService

router = APIRouter()


@router.post("", response_model=SearchResponse)
async def search(
    payload: SearchRequest,
    db: Session = Depends(get_db),
) -> SearchResponse:
    """Search documents using keyword, semantic, or hybrid mode."""
    try:
        if payload.mode.value == "keyword":
            service = KeywordSearchService(session=db)
            results = service.search(
                query=payload.query,
                document_types=payload.document_types,
                source_ids=payload.source_ids,
                date_from=payload.date_from,
                date_to=payload.date_to,
                top_k=payload.top_k,
            )
            return SearchResponse(
                query=payload.query,
                mode="keyword",
                total=len(results),
                results=[SearchResultItem.model_validate(r) for r in results],
            )

        if payload.mode.value == "semantic":
            semantic_service = SemanticSearchService(session=db)
            results = semantic_service.search(
                query=payload.query,
                document_types=payload.document_types,
                source_ids=payload.source_ids,
                date_from=payload.date_from,
                date_to=payload.date_to,
                top_k=payload.top_k,
            )
            return SearchResponse(
                query=payload.query,
                mode="semantic",
                total=len(results),
                results=[SearchResultItem.model_validate(r) for r in results],
            )

        # Hybrid mode (default)
        keyword_service = KeywordSearchService(session=db)
        semantic_service = SemanticSearchService(session=db)
        hybrid_service = HybridSearchService(
            session=db,
            keyword_service=keyword_service,
            semantic_service=semantic_service,
        )
        result = hybrid_service.search(
            query=payload.query,
            document_types=payload.document_types,
            source_ids=payload.source_ids,
            entity_types=payload.entity_types,
            date_from=payload.date_from,
            date_to=payload.date_to,
            top_k=payload.top_k,
        )
        return SearchResponse(
            query=result["query"],
            mode=result["mode"],
            total=result["total"],
            results=[SearchResultItem.model_validate(r) for r in result["results"]],
            warnings=result.get("warnings", []),
        )

    except SearchFailedError:
        raise
    except Exception as exc:
        raise SearchFailedError(
            message=f"Search operation failed: {exc}",
            details={"query": payload.query, "mode": payload.mode.value},
        )


@router.get("/suggestions", response_model=list[SearchSuggestion])
async def get_suggestions(
    query: str = Query(..., min_length=1, description="搜索建议查询文本"),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> list[SearchSuggestion]:
    """Get search suggestions / auto-complete entries."""
    from sqlalchemy import func, select

    from app.models.document import Document

    # Simple suggestion based on document title prefixes
    pattern = f"{query}%"
    stmt = (
        select(Document.canonical_title, func.count())
        .where(
            Document.is_deleted.is_(False),
            Document.canonical_title.ilike(pattern),
        )
        .group_by(Document.canonical_title)
        .order_by(func.count().desc())
        .limit(limit)
    )

    rows = db.execute(stmt).all()
    return [
        SearchSuggestion(query=row[0], count=row[1])
        for row in rows
    ]

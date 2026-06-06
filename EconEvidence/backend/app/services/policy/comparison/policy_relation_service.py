"""PolicyRelationService – extract and manage policy-to-policy relations."""

from __future__ import annotations

import logging
import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.ids import RELATION_PREFIX, generate_id
from app.models.policy import PolicyProfile, PolicyRelation
from app.repositories.policy_repository import PolicyRepository

logger = logging.getLogger(__name__)

# ── Relation extraction patterns ──────────────────────────────────────────

_RELATION_PATTERNS: list[dict] = [
    {
        "relation_type": "implements",
        "pattern": re.compile(r"根据[《「]([^》」]+)[》」][^，。；\n]*制定"),
        "confidence": 0.8,
    },
    {
        "relation_type": "amends",
        "pattern": re.compile(r"对[《「]([^》」]+)[》」][^，。；\n]*进行修订"),
        "confidence": 0.85,
    },
    {
        "relation_type": "repeals",
        "pattern": re.compile(r"[《「]([^》」]+)[》」][^，。；\n]*同时废止"),
        "confidence": 0.85,
    },
    {
        "relation_type": "replaces",
        "pattern": re.compile(r"本(?:通知|决定|规定|办法|意见)[^，。；\n]*自[^，。；\n]*实施之日起[^，。；\n]*替代[《「]([^》」]+)[》」]"),
        "confidence": 0.8,
    },
    {
        "relation_type": "interprets",
        "pattern": re.compile(r"现就[《「]([^》」]+)[》」][^，。；\n]*作如下解释"),
        "confidence": 0.85,
    },
    {
        "relation_type": "draft_of",
        "pattern": re.compile(r"征求意见稿"),
        "confidence": 0.6,
    },
]

# Document number pattern for extracting from referenced text
_DOC_NUMBER_PATTERN = re.compile(r"[（(][^）)]*[\d]+[^）)]*[）)]")


class PolicyRelationService:
    """Extract and manage policy-to-policy relations.

    Supports rule-based extraction from policy text and manual relation creation.
    Attempts to resolve referenced titles to local policies when possible.
    """

    def __init__(self, session: Session, policy_repo: PolicyRepository) -> None:
        self.session = session
        self.policy_repo = policy_repo

    def extract_relations(
        self, policy_id: str, text: str, title: str
    ) -> list[dict]:
        """Extract policy relations from text using rules.

        Patterns:
        - 根据《XXX》制定 → implements
        - 对《XXX》进行修订 → amends
        - 《XXX》同时废止 → repeals
        - 本通知自实施之日起替代《XXX》 → replaces
        - 现就《XXX》作如下解释 → interprets
        - 征求意见稿 → draft_of

        Returns list of:
        {
            "relation_type": "amends",
            "referenced_title": "XXX政策",
            "referenced_document_number": null,
            "raw_text": "对《XXX》进行修订",
            "confidence": 0.7,
            "resolution_status": "unresolved",
            "target_policy_id": null
        }

        Try to match referenced title/document_number to local policies.
        If not found, keep resolution_status as "unresolved".
        Low confidence → mark needs_review.
        """
        relations: list[dict] = []
        combined = f"{title}\n{text}"

        for pattern_def in _RELATION_PATTERNS:
            relation_type = pattern_def["relation_type"]
            base_confidence = pattern_def["confidence"]
            pattern = pattern_def["pattern"]

            for match in pattern.finditer(combined):
                raw_text = match.group(0)

                if relation_type == "draft_of":
                    # Special handling: draft_of references the current policy's
                    # final version, not a captured group
                    referenced_title = title
                    if "征求意见稿" in title:
                        referenced_title = title.replace("征求意见稿", "").strip()
                    elif "（征求意见稿）" in title:
                        referenced_title = title.replace("（征求意见稿）", "").strip()
                    else:
                        # Try to find a referenced policy name nearby
                        nearby = combined[max(0, match.start() - 50):match.end() + 50]
                        title_match = re.search(r"[《「]([^》」]+)[》」]", nearby)
                        if title_match:
                            referenced_title = title_match.group(1)
                        else:
                            continue
                else:
                    referenced_title = match.group(1).strip()

                if not referenced_title:
                    continue

                # Try to extract document number from raw text
                referenced_document_number = None
                doc_num_match = _DOC_NUMBER_PATTERN.search(raw_text)
                if doc_num_match:
                    referenced_document_number = doc_num_match.group(0)

                # Try to resolve to a local policy
                target_policy_id = self.try_resolve_relation(
                    referenced_title, referenced_document_number
                )

                resolution_status = "resolved" if target_policy_id else "unresolved"
                needs_review = base_confidence < 0.7

                relation_data = {
                    "relation_type": relation_type,
                    "referenced_title": referenced_title,
                    "referenced_document_number": referenced_document_number,
                    "raw_text": raw_text,
                    "confidence": base_confidence,
                    "resolution_status": resolution_status,
                    "target_policy_id": target_policy_id,
                    "needs_review": needs_review,
                }
                relations.append(relation_data)

        logger.info(
            "从政策 %s 中提取到 %d 条关联关系",
            policy_id,
            len(relations),
        )
        return relations

    def try_resolve_relation(
        self,
        referenced_title: str,
        referenced_document_number: str | None = None,
    ) -> str | None:
        """Try to find a local policy matching the reference.

        Resolution strategy:
        1. Exact title match
        2. Document number match (if provided)
        3. Fuzzy title match (ILIKE)

        Return policy_id if found, None otherwise.
        """
        # Strategy 1: Exact title match
        stmt = select(PolicyProfile.policy_id).where(
            PolicyProfile.policy_title == referenced_title
        ).limit(1)
        result = self.session.execute(stmt).scalar_one_or_none()
        if result is not None:
            return result

        # Strategy 2: Document number match
        if referenced_document_number is not None:
            # Clean the document number (remove surrounding brackets)
            clean_number = referenced_document_number.strip("（）()")
            stmt = select(PolicyProfile.policy_id).where(
                PolicyProfile.document_number.ilike(f"%{clean_number}%")
            ).limit(1)
            result = self.session.execute(stmt).scalar_one_or_none()
            if result is not None:
                return result

        # Strategy 3: Fuzzy title match
        stmt = select(PolicyProfile.policy_id).where(
            PolicyProfile.policy_title.ilike(f"%{referenced_title}%")
        ).limit(1)
        result = self.session.execute(stmt).scalar_one_or_none()
        if result is not None:
            return result

        return None

    def create_manual_relation(
        self,
        source_policy_id: str,
        target_policy_id: str,
        relation_type: str,
    ) -> dict:
        """Create a manual relation between two policies.

        Returns the created relation data dict.
        """
        # Verify both policies exist
        source = self.policy_repo.get_by_policy_id(source_policy_id)
        if source is None:
            raise ValueError(f"源政策不存在: {source_policy_id}")

        target = self.policy_repo.get_by_policy_id(target_policy_id)
        if target is None:
            raise ValueError(f"目标政策不存在: {target_policy_id}")

        relation_id = generate_id(RELATION_PREFIX)
        relation = self.policy_repo.create_relation(
            relation_id=relation_id,
            source_policy_id=source_policy_id,
            target_policy_id=target_policy_id,
            relation_type=relation_type,
            confidence=1.0,
            resolution_status="resolved",
            verified=True,
            raw_text=None,
            referenced_title=target.policy_title,
            referenced_document_number=target.document_number,
        )

        return {
            "relation_id": relation.relation_id,
            "source_policy_id": relation.source_policy_id,
            "target_policy_id": relation.target_policy_id,
            "relation_type": relation.relation_type,
            "confidence": relation.confidence,
            "resolution_status": relation.resolution_status,
            "verified": relation.verified,
        }

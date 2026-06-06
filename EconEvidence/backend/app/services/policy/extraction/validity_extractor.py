"""PolicyValidityService – determine policy validity status from text and dates."""

from __future__ import annotations

import logging
import re
from datetime import date

logger = logging.getLogger(__name__)

# ── Repeal / invalidation keywords ────────────────────────────────────────

_REPEAL_KEYWORDS = [
    r"废止",
    r"予以废止",
    r"自.*?起废止",
    r"不再执行",
    r"予以撤销",
    r"宣布失效",
    r"失效",
]

_EXPIRED_KEYWORDS = [
    r"过期",
    r"已届满",
    r"期限届满",
]

_DRAFT_KEYWORDS = [
    r"征求意见稿",
    r"草案",
    r"征求意见",
    r"公开征求意见",
]


class PolicyValidityService:
    """Determine policy validity status from text, dates, and relations.

    Possible statuses: effective, expired, repealed, draft, unknown
    """

    def determine_validity(
        self,
        title: str,
        text: str,
        dates: list[dict],
        relations: list | None = None,
    ) -> dict:
        """Determine policy validity status.

        Returns:
        {
            "extracted_status": "effective",
            "derived_status": null,
            "manual_status": null,
            "final_status": "effective",
            "evidence": ["生效日期已过", "未发现废止条款"],
            "confidence": 0.8
        }
        """
        evidence: list[str] = []
        extracted_status = "unknown"
        derived_status: str | None = None
        confidence = 0.5

        combined = f"{title}\n{text}"

        # 1. Check for draft status
        if self._has_draft_keywords(combined):
            extracted_status = "draft"
            evidence.append("标题或正文包含征求意见稿/草案关键词")
            confidence = 0.9
        else:
            # 2. Check for explicit repeal
            if self._has_repeal_keywords(combined):
                extracted_status = "repealed"
                evidence.append("正文包含废止/失效条款")
                confidence = 0.85
            else:
                # 3. Date-based reasoning
                date_status, date_evidence, date_confidence = self._infer_from_dates(dates)
                if date_status:
                    extracted_status = date_status
                    evidence.extend(date_evidence)
                    confidence = date_confidence

                # 4. Check relations for repeal
                if relations:
                    for rel in relations:
                        if isinstance(rel, dict) and rel.get("relation_type") in (
                            "repeals",
                            "replaced_by",
                            "supersedes",
                        ):
                            derived_status = "repealed"
                            evidence.append(f"存在废止关系: {rel.get('relation_type')}")
                            confidence = max(confidence, 0.8)

        # 5. Positive evidence for effective status
        if extracted_status == "unknown":
            effective_date = next(
                (d for d in dates if d.get("date_type") == "effective_date"), None
            )
            publish_date = next(
                (d for d in dates if d.get("date_type") == "publish_date"), None
            )
            if effective_date or publish_date:
                extracted_status = "effective"
                evidence.append("存在发布/生效日期且未发现废止条款")
                confidence = 0.7

        # Determine final status
        final_status = derived_status or extracted_status

        return {
            "extracted_status": extracted_status,
            "derived_status": derived_status,
            "manual_status": None,
            "final_status": final_status,
            "evidence": evidence,
            "confidence": confidence,
        }

    # ── Private helpers ────────────────────────────────────────────────────

    def _has_draft_keywords(self, text: str) -> bool:
        """Check if text contains draft-related keywords."""
        return any(re.search(kw, text) for kw in _DRAFT_KEYWORDS)

    def _has_repeal_keywords(self, text: str) -> bool:
        """Check if text contains repeal-related keywords."""
        return any(re.search(kw, text) for kw in _REPEAL_KEYWORDS)

    def _infer_from_dates(
        self, dates: list[dict]
    ) -> tuple[str | None, list[str], float]:
        """Infer validity status from extracted dates.

        Returns (status, evidence_list, confidence).
        """
        evidence: list[str] = []
        today = date.today()

        # Check repeal date
        repeal_date = next(
            (d for d in dates if d.get("date_type") == "repeal_date"), None
        )
        if repeal_date:
            try:
                r_date = date.fromisoformat(repeal_date["date_value"])
                if r_date <= today:
                    return "repealed", [f"废止日期 {repeal_date['date_value']} 已过"], 0.9
                else:
                    evidence.append(f"废止日期 {repeal_date['date_value']} 尚未到达")
            except (ValueError, KeyError):
                pass

        # Check expiry date
        expiry_date = next(
            (d for d in dates if d.get("date_type") == "expiry_date"), None
        )
        if expiry_date:
            try:
                e_date = date.fromisoformat(expiry_date["date_value"])
                if e_date < today:
                    return "expired", [f"有效期至 {expiry_date['date_value']} 已过期"], 0.9
                else:
                    evidence.append(f"有效期至 {expiry_date['date_value']} 尚未到期")
            except (ValueError, KeyError):
                pass

        # Check effective date
        effective_date = next(
            (d for d in dates if d.get("date_type") == "effective_date"), None
        )
        if effective_date:
            try:
                eff_date = date.fromisoformat(effective_date["date_value"])
                if eff_date <= today:
                    evidence.append(f"生效日期 {effective_date['date_value']} 已过")
                    return "effective", evidence, 0.8
                else:
                    evidence.append(f"生效日期 {effective_date['date_value']} 尚未到达")
                    return "draft", evidence, 0.7
            except (ValueError, KeyError):
                pass

        # Check publish date only
        publish_date = next(
            (d for d in dates if d.get("date_type") == "publish_date"), None
        )
        if publish_date:
            evidence.append(f"发布日期 {publish_date['date_value']}，未发现废止条款")
            return "effective", evidence, 0.6

        return None, evidence, 0.3

"""PolicyTargetExtractor – extract policy targets from text."""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# ── Policy target definitions ─────────────────────────────────────────────

_POLICY_TARGETS: list[dict[str, Any]] = [
    {
        "target_code": "sme",
        "target_label": "中小企业",
        "keywords": ["中小企业", "小微企业", "中小微企业", "民营经济", "民营企业", "中小微"],
    },
    {
        "target_code": "state_owned_enterprise",
        "target_label": "国有企业",
        "keywords": ["国有企业", "国企", "中央企业", "央企"],
    },
    {
        "target_code": "foreign_enterprise",
        "target_label": "外资企业",
        "keywords": ["外资企业", "外商投资", "外资", "外企", "合资企业"],
    },
    {
        "target_code": "high_tech_enterprise",
        "target_label": "高新技术企业",
        "keywords": ["高新技术企业", "高新企业", "科技型企业", "创新型企业", "专精特新"],
    },
    {
        "target_code": "agricultural_sector",
        "target_label": "农业主体",
        "keywords": ["农民", "农户", "农业合作社", "家庭农场", "农业企业", "种粮大户"],
    },
    {
        "target_code": "individual_household",
        "target_label": "个体工商户",
        "keywords": ["个体工商户", "个体户", "灵活就业", "自雇"],
    },
    {
        "target_code": "low_income_group",
        "target_label": "低收入群体",
        "keywords": ["低收入", "困难群众", "低保户", "特困人员", "困难群体"],
    },
    {
        "target_code": "talent",
        "target_label": "人才",
        "keywords": ["高层次人才", "海外人才", "紧缺人才", "专业人才", "技能人才", "科研人员"],
    },
    {
        "target_code": "local_government",
        "target_label": "地方政府",
        "keywords": ["地方政府", "省级政府", "市级政府", "县级政府", "基层政府"],
    },
    {
        "target_code": "financial_institution",
        "target_label": "金融机构",
        "keywords": ["银行", "证券公司", "保险公司", "基金公司", "信托公司", "金融机构"],
    },
    {
        "target_code": "all_enterprises",
        "target_label": "全部企业",
        "keywords": ["各类企业", "所有企业", "企业", "市场主体"],
    },
    {
        "target_code": "all_industries",
        "target_label": "全行业",
        "keywords": ["各行业", "全行业", "所有行业", "各行各业"],
    },
]


class PolicyTargetExtractor:
    """Extract policy targets from policy text.

    Identifies which target groups / beneficiaries a policy is aimed at
    using keyword matching.
    """

    def extract(self, title: str, text: str) -> list[dict]:
        """Extract policy targets from text.

        Returns a list of dicts:
        {
            "target_code": "sme",
            "target_label": "中小企业",
            "score": 0.5,
            "confidence": 0.75,
            "matched_keywords": ["中小企业", "小微企业"],
            "matched_sentences": ["对中小企业给予支持..."],
            "evidence_ids": []
        }
        """
        combined = f"{title}\n{text}"
        sentences = _split_sentences(combined)
        results: list[dict] = []

        for target_def in _POLICY_TARGETS:
            matched_keywords: list[str] = []
            matched_sentences: list[str] = []

            for kw in target_def["keywords"]:
                if kw in combined:
                    matched_keywords.append(kw)
                    for sent in sentences:
                        if kw in sent and sent not in matched_sentences:
                            matched_sentences.append(sent)
                            if len(matched_sentences) >= 3:
                                break

            if matched_keywords:
                score = len(matched_keywords) / len(target_def["keywords"])
                confidence = min(0.5 + score * 0.5, 0.95)
                results.append({
                    "target_code": target_def["target_code"],
                    "target_label": target_def["target_label"],
                    "score": round(score, 3),
                    "confidence": round(confidence, 3),
                    "matched_keywords": matched_keywords,
                    "matched_sentences": matched_sentences[:3],
                    "evidence_ids": [],
                })

        # Sort by score descending
        results.sort(key=lambda r: r["score"], reverse=True)
        return results


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences using Chinese punctuation."""
    parts = re.split(r"[。！？；\n]", text)
    return [p.strip() for p in parts if p.strip()]

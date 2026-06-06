"""PolicyIntensityService – calculate policy intensity score (0-100)."""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# ── Feature definitions ───────────────────────────────────────────────────

_FEATURES: list[dict] = [
    {
        "name": "mandatory_language_score",
        "weight": 15,
        "keywords": ["必须", "应当", "要求", "确保", "务必", "须", "应", "要", "不得", "严禁", "禁止"],
        "description": "强制性语言",
    },
    {
        "name": "financial_support_score",
        "weight": 15,
        "keywords": ["补贴", "资助", "奖励", "专项资金", "财政支持", "资金支持", "奖补", "拨款", "经费", "财政投入"],
        "description": "财政支持力度",
    },
    {
        "name": "quantitative_target_score",
        "weight": 15,
        "keywords": [],  # Detected by regex pattern
        "description": "量化目标",
    },
    {
        "name": "coverage_scope_score",
        "weight": 10,
        "keywords": ["全国", "全行业", "各省市", "各级", "所有", "全面", "全域", "整体"],
        "description": "覆盖范围",
    },
    {
        "name": "implementation_detail_score",
        "weight": 15,
        "keywords": ["实施细则", "操作流程", "实施方案", "执行标准", "操作指南", "具体措施", "操作办法", "办事指南"],
        "description": "实施细节",
    },
    {
        "name": "enforcement_score",
        "weight": 10,
        "keywords": ["监督检查", "处罚", "问责", "追责", "考核", "督查", "审计", "惩戒", "约谈", "通报批评"],
        "description": "执法力度",
    },
    {
        "name": "timeline_clarity_score",
        "weight": 5,
        "keywords": [],  # Detected by regex pattern
        "description": "时间节点清晰度",
    },
    {
        "name": "responsibility_clarity_score",
        "weight": 5,
        "keywords": ["责任部门", "牵头单位", "主管部门", "负责单位", "责任单位", "由...负责", "分工"],
        "description": "责任明确度",
    },
    {
        "name": "supporting_measures_score",
        "weight": 10,
        "keywords": ["配套措施", "配套政策", "配套资金", "保障措施", "组织保障", "制度保障", "人才保障"],
        "description": "配套措施",
    },
]

# Quantitative target patterns
_QUANT_PATTERN = re.compile(
    r"(?:达到|超过|不低于|不少于|不低于|增长|提高|减少|降低|新增)"
    r".*?"
    r"(\d+(?:\.\d+)?(?:%|个百分点|倍|万|亿|千万|百万|亿元|万元|吨|个|家|人|户|项|件|次))"
)

# Timeline patterns
_TIMELINE_PATTERN = re.compile(
    r"(?:截至|到|于|至|期限|在)"
    r".*?"
    r"(\d{4}年\d{1,2}月(?:\d{1,2}日)?)"
    r"(?:前|之前|底|末)"
)


class PolicyIntensityService:
    """Calculate policy intensity score (0-100).

    9 features with weights:
    - mandatory_language_score: 15
    - financial_support_score: 15
    - quantitative_target_score: 15
    - coverage_scope_score: 10
    - implementation_detail_score: 15
    - enforcement_score: 10
    - timeline_clarity_score: 5
    - responsibility_clarity_score: 5
    - supporting_measures_score: 10
    """

    def calculate_intensity(self, title: str, text: str) -> dict:
        """Calculate policy intensity score.

        Returns:
        {
            "score": 65.0,
            "score_version": "v1",
            "level": "high",
            "features": [...],
            "explanation": "政策强度评分仅表示文本层面的实施力度线索，不代表政策真实效果。"
        }
        """
        combined = f"{title}\n{text}"
        sentences = _split_sentences(combined)

        features: list[dict] = []
        total_weighted = 0.0

        for feat_def in _FEATURES:
            raw_value = self._compute_feature(feat_def, combined, sentences)
            weighted_value = raw_value * feat_def["weight"]
            total_weighted += weighted_value

            matched_evidence: list[str] = []
            if feat_def["keywords"]:
                for kw in feat_def["keywords"]:
                    if kw in combined:
                        for sent in sentences:
                            if kw in sent and sent[:60] not in matched_evidence:
                                matched_evidence.append(sent[:60])
                                if len(matched_evidence) >= 3:
                                    break

            features.append({
                "name": feat_def["name"],
                "raw_value": round(raw_value, 3),
                "weighted_value": round(weighted_value, 2),
                "matched_evidence_ids": matched_evidence[:3],
                "explanation": f"{feat_def['description']}: 原始值={raw_value:.2f}, 加权值={weighted_value:.2f}",
            })

        score = min(total_weighted, 100.0)
        level = self._score_to_level(score)

        return {
            "score": round(score, 1),
            "score_version": "v1",
            "level": level,
            "features": features,
            "explanation": "政策强度评分仅表示文本层面的实施力度线索，不代表政策真实效果。",
        }

    # ── Feature computation ────────────────────────────────────────────────

    def _compute_feature(
        self,
        feat_def: dict,
        combined_text: str,
        sentences: list[str],
    ) -> float:
        """Compute a single feature's raw value (0-1)."""
        name = feat_def["name"]

        if name == "quantitative_target_score":
            return self._compute_quantitative_target(combined_text)

        if name == "timeline_clarity_score":
            return self._compute_timeline_clarity(combined_text)

        # Keyword-based features
        keywords = feat_def.get("keywords", [])
        if not keywords:
            return 0.0

        matched_count = sum(1 for kw in keywords if kw in combined_text)
        # Normalize: 0 matches → 0, 1-2 → 0.3, 3-5 → 0.6, 6+ → 1.0
        if matched_count == 0:
            return 0.0
        elif matched_count <= 2:
            return 0.3
        elif matched_count <= 5:
            return 0.6
        else:
            return 1.0

    def _compute_quantitative_target(self, text: str) -> float:
        """Compute quantitative target score based on number patterns."""
        matches = _QUANT_PATTERN.findall(text)
        if not matches:
            return 0.0
        # 1-2 targets → 0.3, 3-5 → 0.6, 6+ → 1.0
        count = len(matches)
        if count <= 2:
            return 0.3
        elif count <= 5:
            return 0.6
        else:
            return 1.0

    def _compute_timeline_clarity(self, text: str) -> float:
        """Compute timeline clarity score based on deadline patterns."""
        matches = _TIMELINE_PATTERN.findall(text)
        if not matches:
            return 0.0
        if len(matches) == 1:
            return 0.5
        return 1.0

    # ── Helpers ────────────────────────────────────────────────────────────

    @staticmethod
    def _score_to_level(score: float) -> str:
        """Convert a numeric score to a qualitative level."""
        if score >= 70:
            return "high"
        elif score >= 40:
            return "medium"
        elif score > 0:
            return "low"
        else:
            return "unknown"


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences."""
    parts = re.split(r"[。！？；\n]", text)
    return [p.strip() for p in parts if p.strip()]

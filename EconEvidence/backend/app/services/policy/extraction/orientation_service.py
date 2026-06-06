"""PolicyOrientationService – determine policy orientation (supportive / restrictive / neutral / mixed)."""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# ── Keyword definitions ───────────────────────────────────────────────────

_SUPPORTIVE_KEYWORDS: list[str] = [
    "支持", "鼓励", "促进", "扩大", "降低", "减免", "补贴",
    "奖励", "扶持", "优惠", "加快", "推动", "推进", "加强",
    "提升", "优化", "完善", "保障", "培育", "发展", "壮大",
    "放宽", "开放", "引导", "激励", "帮助", "保护", "改善",
    "增加", "增长", "振兴", "激活", "释放", "赋能",
]

_RESTRICTIVE_KEYWORDS: list[str] = [
    "限制", "禁止", "暂停", "压减", "提高门槛", "处罚", "收紧",
    "严控", "取缔", "关停", "整顿", "规范", "遏制", "打击",
    "清退", "削减", "约束", "管控", "严禁", "不得", "不准",
    "追责", "问责", "惩戒", "没收", "吊销", "淘汰",
]

# Negation words that can flip orientation
_NEGATION_WORDS: list[str] = [
    "不得", "不准", "不应", "不宜", "禁止", "严禁", "无须", "无需",
]


class PolicyOrientationService:
    """Determine policy orientation: supportive, restrictive, neutral, mixed, unknown.

    Considers:
    - Supportive keywords
    - Restrictive keywords
    - Negation words
    - Mixed when both present
    """

    def determine_orientation(self, title: str, text: str) -> dict:
        """Determine policy orientation from title and text.

        Returns:
        {
            "orientation": "supportive",
            "confidence": 0.8,
            "supportive_evidence": ["支持先进制造业", "促进数字化转型"],
            "restrictive_evidence": [],
            "explanation": "政策文本包含多个支持性表述..."
        }
        """
        combined = f"{title}\n{text}"
        sentences = _split_sentences(combined)

        supportive_evidence: list[str] = []
        restrictive_evidence: list[str] = []

        for sentence in sentences:
            has_supportive = any(kw in sentence for kw in _SUPPORTIVE_KEYWORDS)
            has_restrictive = any(kw in sentence for kw in _RESTRICTIVE_KEYWORDS)
            has_negation = any(kw in sentence for kw in _NEGATION_WORDS)

            # Negation can flip supportive to restrictive
            if has_supportive and has_negation:
                # e.g. "不得支持" is unlikely, but "不得限制" flips restrictive
                pass

            if has_supportive and not has_negation:
                matched_kw = [kw for kw in _SUPPORTIVE_KEYWORDS if kw in sentence]
                evidence_text = sentence[:80] + ("..." if len(sentence) > 80 else "")
                if evidence_text not in supportive_evidence:
                    supportive_evidence.append(evidence_text)

            if has_restrictive:
                matched_kw = [kw for kw in _RESTRICTIVE_KEYWORDS if kw in sentence]
                evidence_text = sentence[:80] + ("..." if len(sentence) > 80 else "")
                if evidence_text not in restrictive_evidence:
                    restrictive_evidence.append(evidence_text)

        # Determine orientation
        has_s = len(supportive_evidence) > 0
        has_r = len(restrictive_evidence) > 0

        if has_s and has_r:
            orientation = "mixed"
            s_ratio = len(supportive_evidence) / (len(supportive_evidence) + len(restrictive_evidence))
            confidence = 0.5 + abs(s_ratio - 0.5) * 0.6
        elif has_s:
            orientation = "supportive"
            confidence = min(0.5 + len(supportive_evidence) * 0.1, 0.95)
        elif has_r:
            orientation = "restrictive"
            confidence = min(0.5 + len(restrictive_evidence) * 0.1, 0.95)
        else:
            orientation = "neutral"
            confidence = 0.4

        # Generate explanation
        explanation = _generate_explanation(orientation, supportive_evidence, restrictive_evidence)

        return {
            "orientation": orientation,
            "confidence": round(confidence, 3),
            "supportive_evidence": supportive_evidence[:10],
            "restrictive_evidence": restrictive_evidence[:10],
            "explanation": explanation,
        }


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences."""
    parts = re.split(r"[。！？；\n]", text)
    return [p.strip() for p in parts if p.strip()]


def _generate_explanation(
    orientation: str,
    supportive: list[str],
    restrictive: list[str],
) -> str:
    """Generate a human-readable explanation of the orientation determination."""
    if orientation == "supportive":
        return (
            f"政策文本包含{len(supportive)}个支持性表述，"
            f"未发现限制性条款，判定为支持性政策。"
        )
    elif orientation == "restrictive":
        return (
            f"政策文本包含{len(restrictive)}个限制性表述，"
            f"未发现支持性条款，判定为限制性政策。"
        )
    elif orientation == "mixed":
        return (
            f"政策文本同时包含{len(supportive)}个支持性表述和"
            f"{len(restrictive)}个限制性表述，判定为混合型政策。"
        )
    else:
        return "政策文本未发现明显的支持性或限制性表述，判定为中性政策。"

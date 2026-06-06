"""PolicyToolExtractor – extract policy tools from text."""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# ── Policy tool definitions ───────────────────────────────────────────────

_POLICY_TOOLS: list[dict[str, Any]] = [
    {
        "tool_code": "fiscal_subsidy",
        "tool_label": "财政补贴",
        "keywords": ["补贴", "资助", "补助", "奖励资金", "专项资金", "奖补", "拨款"],
    },
    {
        "tool_code": "tax_incentive",
        "tool_label": "税收优惠",
        "keywords": ["减税", "免税", "退税", "税收优惠", "税收减免", "税率降低", "加计扣除"],
    },
    {
        "tool_code": "credit_support",
        "tool_label": "信贷支持",
        "keywords": ["信贷", "贷款", "融资", "再贷款", "贴息", "担保", "信用贷款"],
    },
    {
        "tool_code": "direct_funding",
        "tool_label": "直接资金支持",
        "keywords": ["专项资金", "中央预算", "财政资金", "转移支付", "直接拨款"],
    },
    {
        "tool_code": "price_control",
        "tool_label": "价格管制",
        "keywords": ["限价", "价格管制", "价格干预", "指导价", "最高限价", "最低收购价"],
    },
    {
        "tool_code": "quota_system",
        "tool_label": "配额制度",
        "keywords": ["配额", "指标", "额度", "限额", "总量控制"],
    },
    {
        "tool_code": "entry_regulation",
        "tool_label": "准入管制",
        "keywords": ["准入", "审批", "核准", "备案", "许可", "资质", "负面清单"],
    },
    {
        "tool_code": "standards_setting",
        "tool_label": "标准制定",
        "keywords": ["标准", "规范", "技术规范", "行业标准", "国家标准", "质量标准"],
    },
    {
        "tool_code": "information_disclosure",
        "tool_label": "信息披露",
        "keywords": ["信息披露", "公开", "公示", "透明度", "信息公开"],
    },
    {
        "tool_code": "administrative_punishment",
        "tool_label": "行政处罚",
        "keywords": ["处罚", "罚款", "责令", "吊销", "没收", "行政强制"],
    },
    {
        "tool_code": "industry_guidance",
        "tool_label": "产业引导",
        "keywords": ["引导", "鼓励", "支持发展", "优先发展", "重点发展", "培育"],
    },
    {
        "tool_code": "pilot_demonstration",
        "tool_label": "试点示范",
        "keywords": ["试点", "示范", "先行先试", "试验区", "示范区"],
    },
    {
        "tool_code": "talent_policy",
        "tool_label": "人才政策",
        "keywords": ["人才引进", "人才补贴", "住房补贴", "落户", "人才公寓", "千人计划"],
    },
    {
        "tool_code": "land_policy",
        "tool_label": "土地政策",
        "keywords": ["土地供应", "用地指标", "土地出让", "工业用地", "土地流转"],
    },
]


class PolicyToolExtractor:
    """Extract policy tools from policy text.

    Identifies which policy instruments / tools are mentioned in the text
    using keyword matching.
    """

    def extract(self, title: str, text: str) -> list[dict]:
        """Extract policy tools from text.

        Returns a list of dicts:
        {
            "tool_code": "fiscal_subsidy",
            "tool_label": "财政补贴",
            "score": 0.6,
            "confidence": 0.8,
            "matched_keywords": ["补贴", "资助"],
            "matched_sentences": ["对符合条件的企业给予补贴..."],
            "evidence_ids": []
        }
        """
        combined = f"{title}\n{text}"
        sentences = _split_sentences(combined)
        results: list[dict] = []

        for tool_def in _POLICY_TOOLS:
            matched_keywords: list[str] = []
            matched_sentences: list[str] = []

            for kw in tool_def["keywords"]:
                if kw in combined:
                    matched_keywords.append(kw)
                    # Find sentences containing the keyword
                    for sent in sentences:
                        if kw in sent and sent not in matched_sentences:
                            matched_sentences.append(sent)
                            if len(matched_sentences) >= 3:
                                break

            if matched_keywords:
                score = len(matched_keywords) / len(tool_def["keywords"])
                confidence = min(0.5 + score * 0.5, 0.95)
                results.append({
                    "tool_code": tool_def["tool_code"],
                    "tool_label": tool_def["tool_label"],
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

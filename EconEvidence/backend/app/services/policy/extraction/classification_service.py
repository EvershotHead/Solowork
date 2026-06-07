"""PolicyClassificationService – classify policies using taxonomy rules."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

# ── Built-in taxonomy data ────────────────────────────────────────────────

_TOPIC_TAXONOMY: list[dict[str, Any]] = [
    {"code": "macro_economy", "label": "宏观经济", "keywords": ["宏观经济", "GDP", "经济增速", "经济运行", "经济形势", "经济监测"], "negative_keywords": []},
    {"code": "fiscal_policy", "label": "财政政策", "keywords": ["财政", "税收", "减税", "降费", "专项债", "预算", "财政赤字"], "negative_keywords": []},
    {"code": "monetary_policy", "label": "货币政策", "keywords": ["货币", "利率", "存款准备金", "公开市场", "再贷款", "流动性", "信贷"], "negative_keywords": []},
    {"code": "industrial_policy", "label": "产业政策", "keywords": ["产业", "制造业", "服务业", "产业链", "产业集群", "产业升级", "产业转型"], "negative_keywords": []},
    {"code": "trade_policy", "label": "贸易政策", "keywords": ["贸易", "进出口", "关税", "外贸", "自贸区", "自贸协定", "跨境电商"], "negative_keywords": []},
    {"code": "investment_policy", "label": "投资政策", "keywords": ["投资", "固定资产投资", "基础设施", "PPP", "招商引资", "外商投资"], "negative_keywords": []},
    {"code": "employment_policy", "label": "就业政策", "keywords": ["就业", "失业", "创业", "职业培训", "劳动力", "人才引进"], "negative_keywords": []},
    {"code": "social_security", "label": "社会保障", "keywords": ["社保", "养老", "医疗保险", "失业保险", "公积金", "低保"], "negative_keywords": []},
    {"code": "environmental_policy", "label": "环保政策", "keywords": ["环保", "碳排放", "碳中和", "绿色", "节能", "污染防治", "生态"], "negative_keywords": []},
    {"code": "technology_policy", "label": "科技政策", "keywords": ["科技", "创新", "研发", "数字化", "人工智能", "大数据", "5G", "半导体"], "negative_keywords": []},
    {"code": "financial_regulation", "label": "金融监管", "keywords": ["金融监管", "银行", "证券", "保险", "信托", "基金", "风险防控", "影子银行"], "negative_keywords": []},
    {"code": "real_estate", "label": "房地产政策", "keywords": ["房地产", "住房", "土地", "棚改", "保障房", "商品房", "房贷"], "negative_keywords": []},
    {"code": "energy_policy", "label": "能源政策", "keywords": ["能源", "电力", "石油", "天然气", "新能源", "光伏", "风电", "核电"], "negative_keywords": []},
    {"code": "agriculture_policy", "label": "农业政策", "keywords": ["农业", "农村", "粮食", "乡村振兴", "农产品", "耕地", "种业"], "negative_keywords": []},
    {"code": "education_policy", "label": "教育政策", "keywords": ["教育", "学校", "义务教育", "高等教育", "职业教育", "双减"], "negative_keywords": []},
    {"code": "health_policy", "label": "医疗卫生", "keywords": ["医疗", "卫生", "医保", "药品", "医院", "公共卫生", "疫情防控"], "negative_keywords": []},
]


class PolicyClassificationService:
    """Classify policies using keyword-based taxonomy rules.

    Supports loading taxonomy from a JSON file or using the built-in
    default taxonomy.
    """

    def __init__(self, taxonomy_path: Path | None = None) -> None:
        self._taxonomy_cache: dict[str, list[dict]] = {}
        if taxonomy_path is not None:
            self._load_taxonomy_file(taxonomy_path)

    def classify(
        self,
        title: str,
        text: str,
        issuer_ids: list[str] | None = None,
    ) -> list[dict]:
        """Classify policy using taxonomy rules.

        Returns a list of classification result dicts:
        {
            "classification_type": "topic",
            "classification_code": "macro_economy",
            "classification_label": "宏观经济",
            "confidence": 0.8,
            "score": 0.6,
            "extraction_method": "rule",
            "evidence_ids": [...],
            "matched_keywords": ["宏观经济", "GDP"]
        }
        """
        combined = f"{title}\n{text}"
        results: list[dict] = []

        # Topic classification
        topic_taxonomy = self._load_taxonomy("topic")
        for entry in topic_taxonomy:
            matched = self._match_keywords(
                combined,
                entry.get("keywords", []),
                entry.get("negative_keywords", []),
            )
            if matched:
                score = len(matched) / max(len(entry.get("keywords", [])), 1)
                confidence = min(0.5 + score * 0.5, 0.95)
                results.append({
                    "classification_type": "topic",
                    "classification_code": entry["code"],
                    "classification_label": entry["label"],
                    "confidence": confidence,
                    "score": score,
                    "extraction_method": "rule",
                    "evidence_ids": [],
                    "matched_keywords": matched,
                })

        # Sort by score descending
        results.sort(key=lambda r: r["score"], reverse=True)

        return results

    # ── Taxonomy loading ───────────────────────────────────────────────────

    # Mapping from taxonomy type key to (yaml filename, top-level key in yaml)
    _TAXONOMY_YAML_MAP: dict[str, tuple[str, str]] = {
        "tool": ("policy_tools.yaml", "tools"),
        "target": ("policy_targets.yaml", "targets"),
        "industry": ("industries.yaml", "industries"),
    }

    # Region taxonomy is stored as JSON in dictionaries/
    _REGION_JSON_PATH = Path(__file__).resolve().parents[5] / "data" / "dictionaries" / "regions.json"

    def _load_taxonomy(self, taxonomy_type: str) -> list[dict]:
        """Load taxonomy by type. Returns built-in defaults if no file loaded."""
        if taxonomy_type in self._taxonomy_cache:
            return self._taxonomy_cache[taxonomy_type]

        if taxonomy_type == "topic":
            self._taxonomy_cache[taxonomy_type] = _TOPIC_TAXONOMY
            return _TOPIC_TAXONOMY

        # Region taxonomy is stored as JSON in dictionaries/
        if taxonomy_type == "region":
            return self._load_region_taxonomy()

        # Try loading from YAML file
        mapping = self._TAXONOMY_YAML_MAP.get(taxonomy_type)
        if mapping:
            yaml_filename, top_key = mapping
            yaml_path = Path(__file__).resolve().parents[5] / "data" / "taxonomies" / yaml_filename
            if yaml_path.exists():
                try:
                    with open(yaml_path, encoding="utf-8") as f:
                        data = yaml.safe_load(f)
                    entries = data.get(top_key, []) if isinstance(data, dict) else []
                    self._taxonomy_cache[taxonomy_type] = entries
                    return entries
                except Exception as exc:
                    logger.warning("加载分类法YAML文件失败 %s: %s", yaml_path, exc)

        return []

    def _load_region_taxonomy(self) -> list[dict]:
        """Load region taxonomy from the JSON dictionary file."""
        if "region" in self._taxonomy_cache:
            return self._taxonomy_cache["region"]
        json_path = self._REGION_JSON_PATH
        if not json_path.exists():
            return []
        try:
            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)
            entries = []
            for r in data.get("regions", []):
                entries.append({
                    "code": r.get("region_code", ""),
                    "label": r.get("canonical_name", ""),
                    "description": None,
                    "keywords": [r.get("canonical_name", "")] + r.get("aliases", []),
                    "parent_code": r.get("parent_region"),
                    "region_type": r.get("region_type", "unknown"),
                })
            self._taxonomy_cache["region"] = entries
            return entries
        except Exception as exc:
            logger.warning("加载地区分类法JSON文件失败 %s: %s", json_path, exc)
            return []

    def _load_taxonomy_file(self, path: Path) -> None:
        """Load taxonomy definitions from a JSON file."""
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for tax_type, entries in data.items():
                    if isinstance(entries, list):
                        self._taxonomy_cache[tax_type] = entries
            logger.info("已加载分类法文件: %s", path)
        except Exception as exc:
            logger.warning("加载分类法文件失败 %s: %s", path, exc)

    # ── Keyword matching ───────────────────────────────────────────────────

    def _match_keywords(
        self,
        text: str,
        keywords: list[str],
        negative_keywords: list[str],
    ) -> list[str]:
        """Return the list of keywords that match the text.

        If any negative keyword matches, returns an empty list.
        """
        # Check negative keywords first
        for nk in negative_keywords:
            if nk in text:
                return []

        matched = [kw for kw in keywords if kw in text]
        return matched

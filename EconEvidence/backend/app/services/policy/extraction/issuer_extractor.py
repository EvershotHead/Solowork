"""PolicyIssuerExtractor – extract policy issuers from text, title, and metadata."""

from __future__ import annotations

import logging
import re
from typing import Any

from sqlalchemy.orm import Session

from app.repositories.policy_repository import PolicyRepository

logger = logging.getLogger(__name__)

# ── Known issuer patterns ─────────────────────────────────────────────────

# Canonical issuer database – maps mention text to canonical info.
# In production this would come from the policy_issuers table; this serves
# as a rule-based fallback.
_ISSUER_PATTERNS: list[dict[str, Any]] = [
    {
        "mention_patterns": [r"国务院"],
        "canonical_name": "中华人民共和国国务院",
        "short_name": "国务院",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"国务院办公厅", r"国办"],
        "canonical_name": "国务院办公厅",
        "short_name": "国办",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"国家发展改革委", r"国家发展和改革委员会", r"发改委"],
        "canonical_name": "国家发展和改革委员会",
        "short_name": "国家发展改革委",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"财政部"],
        "canonical_name": "中华人民共和国财政部",
        "short_name": "财政部",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"商务部"],
        "canonical_name": "中华人民共和国商务部",
        "short_name": "商务部",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"中国人民银行", r"央行", r"人民银行"],
        "canonical_name": "中国人民银行",
        "short_name": "人民银行",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"工业和信息化部", r"工信部"],
        "canonical_name": "中华人民共和国工业和信息化部",
        "short_name": "工信部",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"住房和城乡建设部", r"住建部"],
        "canonical_name": "中华人民共和国住房和城乡建设部",
        "short_name": "住建部",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"农业农村部"],
        "canonical_name": "中华人民共和国农业农村部",
        "short_name": "农业农村部",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"科学技术部", r"科技部"],
        "canonical_name": "中华人民共和国科学技术部",
        "short_name": "科技部",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"教育部"],
        "canonical_name": "中华人民共和国教育部",
        "short_name": "教育部",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"人力资源和社会保障部", r"人社部"],
        "canonical_name": "中华人民共和国人力资源和社会保障部",
        "short_name": "人社部",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"生态环境部"],
        "canonical_name": "中华人民共和国生态环境部",
        "short_name": "生态环境部",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"自然资源部"],
        "canonical_name": "中华人民共和国自然资源部",
        "short_name": "自然资源部",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"交通运输部"],
        "canonical_name": "中华人民共和国交通运输部",
        "short_name": "交通运输部",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"市场监管总局", r"国家市场监督管理总局"],
        "canonical_name": "国家市场监督管理总局",
        "short_name": "市场监管总局",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"海关总署"],
        "canonical_name": "中华人民共和国海关总署",
        "short_name": "海关总署",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"国家税务总局", r"税务总局"],
        "canonical_name": "国家税务总局",
        "short_name": "税务总局",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"国家金融监督管理总局", r"金融监管总局"],
        "canonical_name": "国家金融监督管理总局",
        "short_name": "金融监管总局",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"中国证券监督管理委员会", r"证监会"],
        "canonical_name": "中国证券监督管理委员会",
        "short_name": "证监会",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
    {
        "mention_patterns": [r"中国银行保险监督管理委员会", r"银保监会"],
        "canonical_name": "中国银行保险监督管理委员会",
        "short_name": "银保监会",
        "issuer_type": "central_government",
        "administrative_level": "national",
    },
]

# Joint-issuer separator patterns
_JOINT_SEPARATORS = re.compile(r"[、，,及与和]")


class PolicyIssuerExtractor:
    """Extract policy issuers from text, title, and metadata.

    Extraction sources (in priority order):
    1. Page metadata (meta tags)
    2. Title prefix (e.g. "国务院关于...")
    3. Text near title
    4. Document body signature / 落款
    5. Document number prefix
    6. Source default issuer
    """

    def __init__(self, session: Session, policy_repo: PolicyRepository) -> None:
        self.session = session
        self.policy_repo = policy_repo

    def extract_issuers(
        self,
        text: str,
        title: str,
        metadata: dict | None = None,
    ) -> list[dict]:
        """Extract issuers from all available sources.

        Returns a list of issuer dicts, each containing:
        - mention_text, canonical_name, short_name, issuer_type,
          role (primary | joint), confidence, extraction_method, evidence_text
        """
        results: list[dict] = []
        seen_mentions: set[str] = set()
        metadata = metadata or {}

        # 1. Metadata-based extraction
        meta_issuer = metadata.get("issuer") or metadata.get("author")
        if meta_issuer:
            for issuer in self._split_joint_issuers(meta_issuer):
                matched = self._match_issuer_pattern(issuer)
                if matched and matched["mention_text"] not in seen_mentions:
                    results.append({
                        **matched,
                        "role": "primary" if not results else "joint",
                        "confidence": 0.95,
                        "extraction_method": "metadata",
                        "evidence_text": meta_issuer,
                    })
                    seen_mentions.add(matched["mention_text"])

        # 2. Title prefix extraction
        title_issuers = self._extract_from_title_prefix(title)
        for issuer in title_issuers:
            if issuer["mention_text"] not in seen_mentions:
                results.append({
                    **issuer,
                    "role": "primary" if not any(
                        r["extraction_method"] == "title_prefix" for r in results
                    ) else "joint",
                    "confidence": 0.9,
                    "extraction_method": "title_prefix",
                    "evidence_text": title[:50],
                })
                seen_mentions.add(issuer["mention_text"])

        # 3. Document body signature (落款)
        signature_issuers = self._extract_from_signature(text)
        for issuer in signature_issuers:
            if issuer["mention_text"] not in seen_mentions:
                results.append({
                    **issuer,
                    "role": "primary" if not results else "joint",
                    "confidence": 0.85,
                    "extraction_method": "signature",
                    "evidence_text": issuer.get("evidence_text", ""),
                })
                seen_mentions.add(issuer["mention_text"])

        # 4. Document number prefix
        doc_num_issuers = self._extract_from_document_number(text, title)
        for issuer in doc_num_issuers:
            if issuer["mention_text"] not in seen_mentions:
                results.append({
                    **issuer,
                    "role": "primary" if not results else "joint",
                    "confidence": 0.8,
                    "extraction_method": "document_number_prefix",
                    "evidence_text": issuer.get("evidence_text", ""),
                })
                seen_mentions.add(issuer["mention_text"])

        # Ensure at least a primary role
        if results and all(r["role"] == "joint" for r in results):
            results[0]["role"] = "primary"

        return results

    # ── Extraction methods ─────────────────────────────────────────────────

    def _extract_from_title_prefix(self, title: str) -> list[dict]:
        """Extract issuers from title prefix patterns like '国务院关于...'."""
        results: list[dict] = []

        # Pattern: "XXX关于", "XXX关于印发", "XXX令", etc.
        prefix_match = re.match(r"^(.+?)(关于|令|公告|通告|通报|决定|批复|指示)", title)
        if prefix_match:
            prefix_text = prefix_match.group(1).strip()
            for mention in self._split_joint_issuers(prefix_text):
                matched = self._match_issuer_pattern(mention)
                if matched:
                    results.append(matched)

        # Pattern: joint issuance "XXX、XXX联合发布/联合印发"
        joint_match = re.search(
            r"(.+?)(?:联合发布|联合印发|联合通知|联合公告)", title
        )
        if joint_match:
            prefix_text = joint_match.group(1).strip()
            for mention in self._split_joint_issuers(prefix_text):
                matched = self._match_issuer_pattern(mention)
                if matched and matched["mention_text"] not in {
                    r["mention_text"] for r in results
                }:
                    results.append(matched)

        return results

    def _extract_from_signature(self, text: str) -> list[dict]:
        """Extract issuers from document body signature (落款)."""
        results: list[dict] = []

        # Look for signature block at the end of the document
        # Typical pattern: issuer name followed by date at the end
        lines = text.strip().split("\n")
        tail_lines = lines[-10:] if len(lines) >= 10 else lines

        for line in reversed(tail_lines):
            line = line.strip()
            if not line:
                continue

            # Skip date-only lines
            if re.match(r"^\d{4}年\d{1,2}月\d{1,2}日$", line):
                continue

            # Check if line matches an issuer pattern
            for mention in self._split_joint_issuers(line):
                matched = self._match_issuer_pattern(mention)
                if matched:
                    matched["evidence_text"] = line
                    results.append(matched)

            # Stop after finding signature content
            if results:
                break

        return results

    def _extract_from_document_number(self, text: str, title: str) -> list[dict]:
        """Extract issuer hints from document number prefixes.

        E.g. "国发" → 国务院, "国办发" → 国务院办公厅, "发改产业" → 发改委
        """
        results: list[dict] = []
        combined = f"{title} {text}"

        _DOC_NUM_PREFIX_MAP: dict[str, dict] = {
            "国发": {"mention_text": "国务院", "canonical_name": "中华人民共和国国务院", "short_name": "国务院", "issuer_type": "central_government"},
            "国办发": {"mention_text": "国务院办公厅", "canonical_name": "国务院办公厅", "short_name": "国办", "issuer_type": "central_government"},
            "发改": {"mention_text": "国家发展改革委", "canonical_name": "国家发展和改革委员会", "short_name": "国家发展改革委", "issuer_type": "central_government"},
            "财税": {"mention_text": "财政部", "canonical_name": "中华人民共和国财政部", "short_name": "财政部", "issuer_type": "central_government"},
            "银发": {"mention_text": "中国人民银行", "canonical_name": "中国人民银行", "short_name": "人民银行", "issuer_type": "central_government"},
            "教发": {"mention_text": "教育部", "canonical_name": "中华人民共和国教育部", "short_name": "教育部", "issuer_type": "central_government"},
            "工信": {"mention_text": "工信部", "canonical_name": "中华人民共和国工业和信息化部", "short_name": "工信部", "issuer_type": "central_government"},
        }

        # Find document numbers
        doc_num_pattern = re.compile(r"([\u4e00-\u9fff]{2,4})〔\d{4}〕\d+号")
        for match in doc_num_pattern.finditer(combined):
            prefix = match.group(1)
            if prefix in _DOC_NUM_PREFIX_MAP:
                info = _DOC_NUM_PREFIX_MAP[prefix].copy()
                info["evidence_text"] = match.group(0)
                results.append(info)

        return results

    # ── Helpers ────────────────────────────────────────────────────────────

    def _split_joint_issuers(self, text: str) -> list[str]:
        """Split joint issuer text by common separators.

        E.g. "国家发展改革委、财政部、商务部联合发布" →
             ["国家发展改革委", "财政部", "商务部联合发布"]
        Then clean trailing verbs.
        """
        parts = _JOINT_SEPARATORS.split(text)
        # Clean trailing joint-issuance verbs
        cleaned: list[str] = []
        _trailing_verbs = re.compile(r"(联合发布|联合印发|联合通知|联合公告|发布|印发|通知|公告|关于).*$")
        for part in parts:
            part = part.strip()
            if not part:
                continue
            # Remove trailing verbs only if the part is not purely a verb
            stripped = _trailing_verbs.sub("", part).strip()
            cleaned.append(stripped if stripped else part)
        return cleaned

    def _match_issuer_pattern(self, mention: str) -> dict | None:
        """Match a mention string against known issuer patterns.

        Returns a dict with mention_text, canonical_name, short_name, issuer_type
        or None if no match.
        """
        for pattern_info in _ISSUER_PATTERNS:
            for pat in pattern_info["mention_patterns"]:
                if re.search(pat, mention):
                    return {
                        "mention_text": mention,
                        "canonical_name": pattern_info["canonical_name"],
                        "short_name": pattern_info["short_name"],
                        "issuer_type": pattern_info["issuer_type"],
                    }

        # Try the database
        db_issuer = self.policy_repo.find_issuer_by_name(mention)
        if db_issuer is not None:
            return {
                "mention_text": mention,
                "canonical_name": db_issuer.canonical_name,
                "short_name": db_issuer.short_name or mention,
                "issuer_type": db_issuer.issuer_type,
            }

        return None

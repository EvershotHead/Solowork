#!/usr/bin/env python3
"""Generate sample data for EconEvidence.

Creates the sample data directory structure, verifies sample markdown files,
generates sample_sources.json, and generates entity dictionaries.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


# ── Paths ──────────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SAMPLES_DIR = DATA_DIR / "samples"
DICTIONARIES_DIR = DATA_DIR / "dictionaries"


# ── Sample sources ─────────────────────────────────────────────────────────

SAMPLE_SOURCES: dict = {
    "sources": [
        {
            "name": "user_upload",
            "display_name": "用户上传",
            "source_type": "user_upload",
            "acquisition_method": "manual_upload",
            "access_level": "user_owned",
            "fulltext_policy": "user_owned_fulltext",
            "redistribution_policy": "internal_use_only",
            "enabled": True,
        },
        {
            "name": "manual_url_import",
            "display_name": "手动URL导入",
            "source_type": "other",
            "acquisition_method": "url_import",
            "access_level": "public",
            "fulltext_policy": "temporary_processing",
            "redistribution_policy": "metadata_only",
            "enabled": True,
        },
        {
            "name": "sample_policy_source",
            "display_name": "示例政策来源",
            "source_type": "government",
            "acquisition_method": "sample",
            "access_level": "public",
            "fulltext_policy": "public_fulltext",
            "redistribution_policy": "allowed",
            "enabled": True,
        },
        {
            "name": "sample_corporate_source",
            "display_name": "示例公司披露来源",
            "source_type": "company",
            "acquisition_method": "sample",
            "access_level": "public",
            "fulltext_policy": "public_fulltext",
            "redistribution_policy": "allowed",
            "enabled": True,
        },
        {
            "name": "sample_academic_source",
            "display_name": "示例学术来源",
            "source_type": "academic",
            "acquisition_method": "sample",
            "access_level": "open_access",
            "fulltext_policy": "open_access_fulltext",
            "redistribution_policy": "allowed",
            "enabled": True,
        },
    ]
}


# ── Entity dictionaries ────────────────────────────────────────────────────

SAMPLE_ENTITIES: dict = {
    "description": "示例文档中的虚构实体",
    "entries": [
        {
            "name": "华远先进制造集团股份有限公司",
            "entity_type": "company",
            "normalized_name": "华远先进制造集团",
            "aliases": ["华远制造", "华远集团"],
        },
        {
            "name": "国家先进制造发展委员会",
            "entity_type": "government_agency",
            "normalized_name": "国家先进制造发展委员会",
            "aliases": ["先进制造委"],
        },
        {
            "name": "长三角地区",
            "entity_type": "region",
            "normalized_name": "长三角地区",
            "aliases": ["长三角"],
        },
        {
            "name": "珠三角地区",
            "entity_type": "region",
            "normalized_name": "珠三角地区",
            "aliases": ["珠三角"],
        },
        {
            "name": "新能源汽车",
            "entity_type": "industry",
            "normalized_name": "新能源汽车",
            "aliases": ["NEV"],
        },
        {
            "name": "先进制造业",
            "entity_type": "industry",
            "normalized_name": "先进制造业",
            "aliases": ["Advanced Manufacturing"],
        },
        {
            "name": "半导体",
            "entity_type": "industry",
            "normalized_name": "半导体",
            "aliases": ["Semiconductor", "芯片"],
        },
        {
            "name": "人工智能",
            "entity_type": "industry",
            "normalized_name": "人工智能",
            "aliases": ["AI", "Artificial Intelligence"],
        },
        {
            "name": "高端装备",
            "entity_type": "industry",
            "normalized_name": "高端装备",
            "aliases": ["High-end Equipment"],
        },
        {
            "name": "数字化转型",
            "entity_type": "academic_concept",
            "normalized_name": "数字化转型",
            "aliases": ["Digital Transformation"],
        },
        {
            "name": "产业政策",
            "entity_type": "academic_concept",
            "normalized_name": "产业政策",
            "aliases": ["Industrial Policy"],
        },
        {
            "name": "供应链",
            "entity_type": "academic_concept",
            "normalized_name": "供应链",
            "aliases": ["Supply Chain"],
        },
    ],
}


# ── Sample markdown files ──────────────────────────────────────────────────

SAMPLE_MARKDOWN_FILES = [
    "sample_industrial_policy.md",
    "sample_company_annual_report.md",
    "sample_academic_paper.md",
]


def _status(label: str, ok: bool) -> None:
    tag = "[OK]" if ok else "[FAIL]"
    print(f"  {tag} {label}")


def create_directories() -> bool:
    """Create the sample data directory structure."""
    print("Creating directories ...")
    all_ok = True
    for d in [
        SAMPLES_DIR,
        DICTIONARIES_DIR,
        DATA_DIR / "exports",
        DATA_DIR / "processed",
        DATA_DIR / "raw",
    ]:
        try:
            d.mkdir(parents=True, exist_ok=True)
            _status(f"Directory: {d.relative_to(PROJECT_ROOT)}", True)
        except OSError as exc:
            _status(f"Directory: {d.relative_to(PROJECT_ROOT)} ({exc})", False)
            all_ok = False
    return all_ok


def verify_sample_files() -> bool:
    """Verify that sample markdown files exist."""
    print("Verifying sample files ...")
    all_ok = True
    for filename in SAMPLE_MARKDOWN_FILES:
        filepath = SAMPLES_DIR / filename
        if filepath.is_file():
            size = filepath.stat().st_size
            _status(f"{filename} ({size} bytes)", True)
        else:
            _status(f"{filename} (missing)", False)
            all_ok = False
    return all_ok


def generate_sample_sources() -> bool:
    """Generate sample_sources.json."""
    print("Generating sample_sources.json ...")
    target = SAMPLES_DIR / "sample_sources.json"
    try:
        target.write_text(
            json.dumps(SAMPLE_SOURCES, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        _status(f"Written to {target.relative_to(PROJECT_ROOT)}", True)
        return True
    except OSError as exc:
        _status(f"Failed to write {target.relative_to(PROJECT_ROOT)} ({exc})", False)
        return False


def generate_entity_dictionaries() -> bool:
    """Generate entity dictionary files."""
    print("Generating entity dictionaries ...")
    all_ok = True

    # sample_entities.json
    target = DICTIONARIES_DIR / "sample_entities.json"
    try:
        target.write_text(
            json.dumps(SAMPLE_ENTITIES, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        _status(f"Written to {target.relative_to(PROJECT_ROOT)}", True)
    except OSError as exc:
        _status(f"Failed to write {target.relative_to(PROJECT_ROOT)} ({exc})", False)
        all_ok = False

    return all_ok


def main() -> None:
    """Run all generation steps."""
    print("=" * 60)
    print("EconEvidence — Sample Data Generator")
    print("=" * 60)

    results: list[bool] = []

    results.append(create_directories())
    results.append(verify_sample_files())
    results.append(generate_sample_sources())
    results.append(generate_entity_dictionaries())

    print()
    if all(results):
        print("All steps completed successfully.")
    else:
        print("Some steps failed — check output above.")
        sys.exit(1)


if __name__ == "__main__":
    main()

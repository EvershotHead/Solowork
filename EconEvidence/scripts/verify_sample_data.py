#!/usr/bin/env python3
"""Verify sample data for EconEvidence.

Checks that all sample files and dictionary files exist and have reasonable sizes.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SAMPLES_DIR = DATA_DIR / "samples"
DICTIONARIES_DIR = DATA_DIR / "dictionaries"

# Minimum file sizes in bytes (to ensure content is not trivially small)
MIN_SAMPLE_SIZE = 500
MIN_DICT_SIZE = 50


# ── Expected files ─────────────────────────────────────────────────────────

SAMPLE_FILES = [
    "sample_industrial_policy.md",
    "sample_company_annual_report.md",
    "sample_academic_paper.md",
    "sample_sources.json",
]

DICTIONARY_FILES = [
    "company_suffixes.json",
    "countries_regions.json",
    "economic_terms.json",
    "government_agencies.json",
    "sample_entities.json",
]


def _check(label: str, ok: bool) -> None:
    tag = "[PASS]" if ok else "[FAIL]"
    print(f"  {tag} {label}")


def check_sample_files() -> bool:
    """Check that all sample files exist and have reasonable sizes."""
    print("Checking sample files ...")
    all_ok = True
    for filename in SAMPLE_FILES:
        filepath = SAMPLES_DIR / filename
        if not filepath.is_file():
            _check(f"{filename} exists", False)
            all_ok = False
            continue
        size = filepath.stat().st_size
        if size < MIN_SAMPLE_SIZE:
            _check(f"{filename} size ({size}B < {MIN_SAMPLE_SIZE}B)", False)
            all_ok = False
        else:
            _check(f"{filename} size ({size}B)", True)
        # For JSON files, validate they parse correctly
        if filename.endswith(".json"):
            try:
                json.loads(filepath.read_text(encoding="utf-8"))
                _check(f"{filename} is valid JSON", True)
            except json.JSONDecodeError as exc:
                _check(f"{filename} JSON parse error: {exc}", False)
                all_ok = False
    return all_ok


def check_dictionary_files() -> bool:
    """Check that all dictionary files exist and have reasonable sizes."""
    print("Checking dictionary files ...")
    all_ok = True
    for filename in DICTIONARY_FILES:
        filepath = DICTIONARIES_DIR / filename
        if not filepath.is_file():
            _check(f"{filename} exists", False)
            all_ok = False
            continue
        size = filepath.stat().st_size
        if size < MIN_DICT_SIZE:
            _check(f"{filename} size ({size}B < {MIN_DICT_SIZE}B)", False)
            all_ok = False
        else:
            _check(f"{filename} size ({size}B)", True)
        # Validate JSON
        try:
            json.loads(filepath.read_text(encoding="utf-8"))
            _check(f"{filename} is valid JSON", True)
        except json.JSONDecodeError as exc:
            _check(f"{filename} JSON parse error: {exc}", False)
            all_ok = False
    return all_ok


def check_sample_content_markers() -> bool:
    """Check that sample markdown files contain required synthetic markers."""
    print("Checking synthetic markers ...")
    all_ok = True
    marker = "本文件为 synthetic sample"
    md_files = [f for f in SAMPLE_FILES if f.endswith(".md")]
    for filename in md_files:
        filepath = SAMPLES_DIR / filename
        if not filepath.is_file():
            continue
        content = filepath.read_text(encoding="utf-8")
        if marker in content:
            _check(f"{filename} contains synthetic marker", True)
        else:
            _check(f"{filename} missing synthetic marker", False)
            all_ok = False
    return all_ok


def main() -> None:
    """Run all verification checks."""
    print("=" * 60)
    print("EconEvidence — Sample Data Verification")
    print("=" * 60)

    results: list[bool] = []
    results.append(check_sample_files())
    results.append(check_dictionary_files())
    results.append(check_sample_content_markers())

    print()
    total = len(results)
    passed = sum(results)
    print(f"Results: {passed}/{total} check groups passed.")

    if all(results):
        print("All verification checks passed.")
    else:
        print("Some verification checks failed — check output above.")
        sys.exit(1)


if __name__ == "__main__":
    main()

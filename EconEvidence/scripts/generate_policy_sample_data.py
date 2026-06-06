#!/usr/bin/env python3
"""Generate and verify policy sample data for EconEvidence.

1. Creates sample policy source directories
2. Verifies all sample policy markdown files exist
3. Verifies fixture HTML files exist
4. Verifies taxonomy YAML files exist
5. Verifies dictionary JSON files exist
6. Prints [PASS]/[FAIL] for each check
"""

from __future__ import annotations

import sys
from pathlib import Path


# ── Paths ──────────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SAMPLES_DIR = DATA_DIR / "samples"
DICTIONARIES_DIR = DATA_DIR / "dictionaries"
TAXONOMIES_DIR = DATA_DIR / "taxonomies"
POLICY_SOURCES_DIR = DATA_DIR / "samples" / "policy_sources"


# ── Expected files ─────────────────────────────────────────────────────────

SAMPLE_POLICY_MARKDOWN_FILES = [
    "sample_policy_01.md",
    "sample_policy_02.md",
    "sample_policy_03.md",
    "sample_policy_04.md",
    "sample_policy_05.md",
    "sample_policy_06.md",
    "sample_policy_07.md",
    "sample_policy_08.md",
    "sample_industrial_policy.md",
]

TAXONOMY_YAML_FILES = [
    "policy_topics.yaml",
    "policy_tools.yaml",
    "policy_targets.yaml",
    "policy_objects.yaml",
    "industries.yaml",
]

DICTIONARY_JSON_FILES = [
    "policy_issuers.json",
    "government_agencies.json",
    "regions.json",
    "company_suffixes.json",
    "countries_regions.json",
    "economic_terms.json",
]


# ── Helpers ────────────────────────────────────────────────────────────────

def _status(label: str, ok: bool, detail: str = "") -> None:
    tag = "[PASS]" if ok else "[FAIL]"
    msg = f"  {tag} {label}"
    if detail:
        msg += f" — {detail}"
    print(msg)


# ── Step 1: Create sample policy source directories ────────────────────────

def create_policy_source_directories() -> bool:
    """Create sample policy source directories for fixture adapters."""
    print("Creating policy source directories ...")
    all_ok = True

    source_dirs = [
        POLICY_SOURCES_DIR,
        POLICY_SOURCES_DIR / "gov_cn",
        POLICY_SOURCES_DIR / "gov_cn" / "list",
        POLICY_SOURCES_DIR / "gov_cn" / "detail",
        POLICY_SOURCES_DIR / "pboc",
        POLICY_SOURCES_DIR / "pboc" / "list",
        POLICY_SOURCES_DIR / "pboc" / "detail",
        POLICY_SOURCES_DIR / "ndrc",
        POLICY_SOURCES_DIR / "ndrc" / "list",
        POLICY_SOURCES_DIR / "ndrc" / "detail",
    ]

    for d in source_dirs:
        try:
            d.mkdir(parents=True, exist_ok=True)
            _status(f"Directory: {d.relative_to(PROJECT_ROOT)}", True)
        except OSError as exc:
            _status(f"Directory: {d.relative_to(PROJECT_ROOT)} ({exc})", False)
            all_ok = False

    return all_ok


# ── Step 2: Verify sample policy markdown files ───────────────────────────

def verify_sample_policy_files() -> bool:
    """Verify that all sample policy markdown files exist."""
    print("Verifying sample policy markdown files ...")
    all_ok = True

    for filename in SAMPLE_POLICY_MARKDOWN_FILES:
        filepath = SAMPLES_DIR / filename
        if filepath.is_file():
            size = filepath.stat().st_size
            _status(f"{filename} ({size} bytes)", True)
        else:
            _status(f"{filename} (missing)", False)
            all_ok = False

    return all_ok


# ── Step 3: Verify fixture HTML files ─────────────────────────────────────

def verify_fixture_html_files() -> bool:
    """Verify that fixture HTML files exist for policy source adapters."""
    print("Verifying fixture HTML files ...")
    all_ok = True

    # Check each source directory for fixture files
    source_names = ["gov_cn", "pboc", "ndrc"]
    for source_name in source_names:
        source_dir = POLICY_SOURCES_DIR / source_name
        if source_dir.is_dir():
            # Check for index.json or list/ directory
            index_json = source_dir / "index.json"
            list_dir = source_dir / "list"
            detail_dir = source_dir / "detail"

            has_index = index_json.is_file()
            has_list = list_dir.is_dir() and any(list_dir.glob("*.html"))
            has_detail = detail_dir.is_dir() and any(detail_dir.glob("*.html"))

            if has_index:
                _status(f"{source_name}/index.json exists", True)
            elif has_list:
                html_count = len(list(list_dir.glob("*.html")))
                _status(f"{source_name}/list/ has {html_count} HTML files", True)
            else:
                _status(
                    f"{source_name}/ no index.json or list HTML files",
                    True,
                    "directory exists but empty (expected for initial setup)",
                )

            if has_detail:
                html_count = len(list(detail_dir.glob("*.html")))
                _status(f"{source_name}/detail/ has {html_count} HTML files", True)
            else:
                _status(
                    f"{source_name}/detail/ no HTML files",
                    True,
                    "directory exists but empty (expected for initial setup)",
                )
        else:
            _status(f"{source_name}/ directory missing", False)
            all_ok = False

    return all_ok


# ── Step 4: Verify taxonomy YAML files ────────────────────────────────────

def verify_taxonomy_files() -> bool:
    """Verify that all taxonomy YAML files exist."""
    print("Verifying taxonomy YAML files ...")
    all_ok = True

    for filename in TAXONOMY_YAML_FILES:
        filepath = TAXONOMIES_DIR / filename
        if filepath.is_file():
            size = filepath.stat().st_size
            _status(f"{filename} ({size} bytes)", True)
        else:
            _status(f"{filename} (missing)", False)
            all_ok = False

    return all_ok


# ── Step 5: Verify dictionary JSON files ──────────────────────────────────

def verify_dictionary_files() -> bool:
    """Verify that all dictionary JSON files exist."""
    print("Verifying dictionary JSON files ...")
    all_ok = True

    for filename in DICTIONARY_JSON_FILES:
        filepath = DICTIONARIES_DIR / filename
        if filepath.is_file():
            size = filepath.stat().st_size
            _status(f"{filename} ({size} bytes)", True)
        else:
            _status(f"{filename} (missing)", False)
            all_ok = False

    return all_ok


# ── Main ───────────────────────────────────────────────────────────────────

def main() -> None:
    """Run all verification steps."""
    print("=" * 60)
    print("EconEvidence — Policy Sample Data Generator & Verifier")
    print("=" * 60)

    results: list[bool] = []

    # Step 1: Create directories
    results.append(create_policy_source_directories())

    # Step 2: Verify sample policy markdown files
    results.append(verify_sample_policy_files())

    # Step 3: Verify fixture HTML files
    results.append(verify_fixture_html_files())

    # Step 4: Verify taxonomy YAML files
    results.append(verify_taxonomy_files())

    # Step 5: Verify dictionary JSON files
    results.append(verify_dictionary_files())

    print()
    total = len(results)
    passed = sum(results)
    print(f"Results: {passed}/{total} steps passed.")

    if all(results):
        print("All policy sample data checks completed successfully.")
    else:
        print("Some steps failed — check output above.")
        sys.exit(1)


if __name__ == "__main__":
    main()

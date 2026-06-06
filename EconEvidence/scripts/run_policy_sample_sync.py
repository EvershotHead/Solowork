#!/usr/bin/env python3
"""Run policy sample sync for EconEvidence.

1. Initializes database connection
2. Creates sample policy sources
3. Registers fixture adapters
4. Executes dry run
5. Executes formal sync
6. Imports sample policies
7. Runs metadata extraction
8. Runs classification
9. Runs intensity scoring
10. Creates policy relations
11. Runs policy search
12. Runs policy comparison
13. Prints results in [PASS]/[FAIL] format

Uses httpx to call API at http://localhost:8000/api/v1/.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

try:
    import httpx
except ImportError:
    print("httpx is required. Install with: pip install httpx")
    sys.exit(1)


# ── Configuration ──────────────────────────────────────────────────────────

API_BASE = "http://localhost:8000/api/v1"
SOURCES_ENDPOINT = f"{API_BASE}/sources"
POLICY_SOURCES_ENDPOINT = f"{API_BASE}/policy-sources"
POLICY_SYNC_ENDPOINT = f"{API_BASE}/policy-sync"
POLICIES_ENDPOINT = f"{API_BASE}/policies"
SEARCH_ENDPOINT = f"{API_BASE}/search"
INGESTION_ENDPOINT = f"{API_BASE}/ingestion"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_SOURCES_PATH = PROJECT_ROOT / "data" / "samples" / "sample_sources.json"

POLL_INTERVAL = 2  # seconds
MAX_POLL_ATTEMPTS = 120  # 4 minutes max wait


# ── Sample policy sources ──────────────────────────────────────────────────

SAMPLE_POLICY_SOURCES: list[dict] = [
    {
        "name": "gov_cn",
        "display_name": "中国政府网",
        "source_type": "government",
        "acquisition_method": "public_web",
        "access_level": "public",
        "fulltext_policy": "available",
        "redistribution_policy": "attribution_required",
        "base_url": "https://www.gov.cn",
        "adapter_name": "gov_cn",
        "enabled": True,
    },
    {
        "name": "pboc",
        "display_name": "中国人民银行",
        "source_type": "government",
        "acquisition_method": "public_web",
        "access_level": "public",
        "fulltext_policy": "available",
        "redistribution_policy": "attribution_required",
        "base_url": "https://www.pbc.gov.cn",
        "adapter_name": "pboc",
        "enabled": True,
    },
    {
        "name": "ndrc",
        "display_name": "国家发改委",
        "source_type": "government",
        "acquisition_method": "public_web",
        "access_level": "public",
        "fulltext_policy": "available",
        "redistribution_policy": "attribution_required",
        "base_url": "https://www.ndrc.gov.cn",
        "adapter_name": "ndrc",
        "enabled": True,
    },
    {
        "name": "fixture_gov_cn",
        "display_name": "测试夹具-中国政府网",
        "source_type": "government",
        "acquisition_method": "sample",
        "access_level": "public",
        "fulltext_policy": "available",
        "redistribution_policy": "open",
        "adapter_name": "fixture",
        "enabled": True,
        "metadata": {
            "fixture_dir": "data/samples/policy_sources/gov_cn",
        },
    },
    {
        "name": "fixture_pboc",
        "display_name": "测试夹具-中国人民银行",
        "source_type": "government",
        "acquisition_method": "sample",
        "access_level": "public",
        "fulltext_policy": "available",
        "redistribution_policy": "open",
        "adapter_name": "fixture",
        "enabled": True,
        "metadata": {
            "fixture_dir": "data/samples/policy_sources/pboc",
        },
    },
    {
        "name": "fixture_ndrc",
        "display_name": "测试夹具-国家发改委",
        "source_type": "government",
        "acquisition_method": "sample",
        "access_level": "public",
        "fulltext_policy": "available",
        "redistribution_policy": "open",
        "adapter_name": "fixture",
        "enabled": True,
        "metadata": {
            "fixture_dir": "data/samples/policy_sources/ndrc",
        },
    },
]


# ── Helpers ────────────────────────────────────────────────────────────────

def _status(label: str, ok: bool, detail: str = "") -> None:
    tag = "[PASS]" if ok else "[FAIL]"
    msg = f"  {tag} {label}"
    if detail:
        msg += f" — {detail}"
    print(msg)


# ── Step 1: Health check ──────────────────────────────────────────────────

def check_api_health(client: httpx.Client) -> bool:
    """Check if the API is reachable."""
    try:
        resp = client.get(f"{API_BASE.replace('/api/v1', '')}/health", timeout=5.0)
        if resp.status_code == 200:
            _status("API health check", True)
            return True
        _status("API health check", False, f"status={resp.status_code}")
        return False
    except httpx.ConnectError:
        _status("API health check", False, "connection refused — is the server running?")
        return False
    except Exception as exc:
        _status("API health check", False, str(exc))
        return False


# ── Step 2: Create sample policy sources ──────────────────────────────────

def create_policy_sources(client: httpx.Client) -> bool:
    """Create sample policy sources via the API."""
    print("Creating sample policy sources ...")
    all_ok = True

    for src in SAMPLE_POLICY_SOURCES:
        try:
            resp = client.post(SOURCES_ENDPOINT, json=src, timeout=10.0)
            if resp.status_code in (200, 201):
                _status(f"Source '{src['name']}' created", True)
            elif resp.status_code == 409 or "already exists" in resp.text.lower():
                _status(f"Source '{src['name']}' already exists", True, "skipped")
            else:
                _status(
                    f"Source '{src['name']}' creation failed",
                    False,
                    f"status={resp.status_code}, body={resp.text[:200]}",
                )
                all_ok = False
        except Exception as exc:
            _status(f"Source '{src['name']}' request error: {exc}", False)
            all_ok = False

    return all_ok


# ── Step 3: Register fixture adapters ─────────────────────────────────────

def register_fixture_adapters(client: httpx.Client) -> bool:
    """Register fixture adapters for testing."""
    print("Registering fixture adapters ...")
    all_ok = True

    fixture_sources = [s for s in SAMPLE_POLICY_SOURCES if s["adapter_name"] == "fixture"]

    for src in fixture_sources:
        try:
            # Test adapter connection
            resp = client.post(
                f"{POLICY_SOURCES_ENDPOINT}/test",
                json={"source_name": src["name"]},
                timeout=15.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                status = data.get("status", "unknown")
                _status(
                    f"Fixture adapter '{src['name']}' test",
                    status == "success",
                    f"status={status}",
                )
            else:
                _status(
                    f"Fixture adapter '{src['name']}' test failed",
                    False,
                    f"status={resp.status_code}",
                )
                all_ok = False
        except Exception as exc:
            _status(f"Fixture adapter '{src['name']}' error: {exc}", False)
            all_ok = False

    return all_ok


# ── Step 4: Dry run sync ──────────────────────────────────────────────────

def execute_dry_run(client: httpx.Client) -> bool:
    """Execute a dry run sync to verify discovery without importing."""
    print("Executing dry run sync ...")

    fixture_sources = [s for s in SAMPLE_POLICY_SOURCES if s["adapter_name"] == "fixture"]

    for src in fixture_sources:
        try:
            resp = client.post(
                f"{POLICY_SYNC_ENDPOINT}/dry-run",
                json={"source_name": src["name"]},
                timeout=30.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                discovered = data.get("discovered_count", 0)
                _status(
                    f"Dry run '{src['name']}'",
                    True,
                    f"discovered {discovered} items",
                )
            else:
                _status(
                    f"Dry run '{src['name']}' failed",
                    False,
                    f"status={resp.status_code}",
                )
        except Exception as exc:
            _status(f"Dry run '{src['name']}' error: {exc}", False)

    return True  # Dry run failures are not fatal


# ── Step 5: Formal sync ──────────────────────────────────────────────────

def execute_formal_sync(client: httpx.Client) -> bool:
    """Execute formal sync to import discovered policies."""
    print("Executing formal sync ...")
    all_ok = True

    fixture_sources = [s for s in SAMPLE_POLICY_SOURCES if s["adapter_name"] == "fixture"]

    for src in fixture_sources:
        try:
            resp = client.post(
                f"{POLICY_SYNC_ENDPOINT}/sync",
                json={"source_name": src["name"]},
                timeout=60.0,
            )
            if resp.status_code in (200, 201):
                data = resp.json()
                sync_run_id = data.get("sync_run_id", "")
                created = data.get("created_count", 0)
                _status(
                    f"Sync '{src['name']}' started",
                    True,
                    f"sync_run_id={sync_run_id}, created={created}",
                )
            else:
                _status(
                    f"Sync '{src['name']}' failed",
                    False,
                    f"status={resp.status_code}, body={resp.text[:200]}",
                )
                all_ok = False
        except Exception as exc:
            _status(f"Sync '{src['name']}' error: {exc}", False)
            all_ok = False

    return all_ok


# ── Step 6: Import sample policies ────────────────────────────────────────

def import_sample_policies(client: httpx.Client) -> bool:
    """Import sample policies via the ingestion API."""
    print("Importing sample policies ...")

    try:
        resp = client.post(
            f"{INGESTION_ENDPOINT}/samples",
            json={"sample_type": "policy"},
            timeout=60.0,
        )
        if resp.status_code in (200, 201):
            data = resp.json()
            job_ids = data.get("job_ids", [])
            _status("Sample policy ingestion started", True, f"job_ids={job_ids}")
            return True
        else:
            _status(
                "Sample policy ingestion failed",
                False,
                f"status={resp.status_code}, body={resp.text[:200]}",
            )
            return False
    except Exception as exc:
        _status(f"Sample policy ingestion error: {exc}", False)
        return False


# ── Step 7: Run metadata extraction ───────────────────────────────────────

def run_metadata_extraction(client: httpx.Client) -> bool:
    """Run metadata extraction on all policies."""
    print("Running metadata extraction ...")

    try:
        resp = client.post(
            f"{POLICIES_ENDPOINT}/extract-metadata",
            json={},
            timeout=120.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            processed = data.get("processed_count", 0)
            _status("Metadata extraction", True, f"processed {processed} policies")
            return True
        else:
            _status(
                "Metadata extraction failed",
                False,
                f"status={resp.status_code}",
            )
            return False
    except Exception as exc:
        _status(f"Metadata extraction error: {exc}", False)
        return False


# ── Step 8: Run classification ────────────────────────────────────────────

def run_classification(client: httpx.Client) -> bool:
    """Run policy classification on all policies."""
    print("Running policy classification ...")

    try:
        resp = client.post(
            f"{POLICIES_ENDPOINT}/classify",
            json={},
            timeout=120.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            processed = data.get("processed_count", 0)
            _status("Policy classification", True, f"processed {processed} policies")
            return True
        else:
            _status(
                "Policy classification failed",
                False,
                f"status={resp.status_code}",
            )
            return False
    except Exception as exc:
        _status(f"Policy classification error: {exc}", False)
        return False


# ── Step 9: Run intensity scoring ─────────────────────────────────────────

def run_intensity_scoring(client: httpx.Client) -> bool:
    """Run intensity scoring on all policies."""
    print("Running intensity scoring ...")

    try:
        resp = client.post(
            f"{POLICIES_ENDPOINT}/score-intensity",
            json={},
            timeout=120.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            processed = data.get("processed_count", 0)
            _status("Intensity scoring", True, f"processed {processed} policies")
            return True
        else:
            _status(
                "Intensity scoring failed",
                False,
                f"status={resp.status_code}",
            )
            return False
    except Exception as exc:
        _status(f"Intensity scoring error: {exc}", False)
        return False


# ── Step 10: Create policy relations ──────────────────────────────────────

def create_policy_relations(client: httpx.Client) -> bool:
    """Extract and create policy relations."""
    print("Creating policy relations ...")

    try:
        resp = client.post(
            f"{POLICIES_ENDPOINT}/extract-relations",
            json={},
            timeout=120.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            relations = data.get("relations_created", 0)
            _status("Policy relations extraction", True, f"created {relations} relations")
            return True
        else:
            _status(
                "Policy relations extraction failed",
                False,
                f"status={resp.status_code}",
            )
            return False
    except Exception as exc:
        _status(f"Policy relations extraction error: {exc}", False)
        return False


# ── Step 11: Run policy search ────────────────────────────────────────────

def run_policy_search(client: httpx.Client) -> bool:
    """Execute sample policy search queries."""
    print("Running policy search queries ...")

    queries = [
        {"query": "产业政策 制造业", "mode": "hybrid", "top_k": 5},
        {"query": "财政补贴 数字化转型", "mode": "hybrid", "top_k": 5},
        {"query": "新能源汽车 供应链", "mode": "keyword", "top_k": 5},
        {"query": "货币政策 利率", "mode": "hybrid", "top_k": 5},
        {"query": "科技创新 研发", "mode": "semantic", "top_k": 5},
    ]

    all_ok = True
    for q in queries:
        try:
            resp = client.post(SEARCH_ENDPOINT, json=q, timeout=30.0)
            if resp.status_code == 200:
                data = resp.json()
                total = data.get("total", 0)
                mode = data.get("mode", q["mode"])
                _status(
                    f"Search '{q['query']}' ({mode})",
                    True,
                    f"returned {total} results",
                )
            else:
                _status(
                    f"Search '{q['query']}' failed",
                    False,
                    f"status={resp.status_code}",
                )
                all_ok = False
        except Exception as exc:
            _status(f"Search '{q['query']}' error: {exc}", False)
            all_ok = False

    return all_ok


# ── Step 12: Run policy comparison ────────────────────────────────────────

def run_policy_comparison(client: httpx.Client) -> bool:
    """Run policy comparison between sample policies."""
    print("Running policy comparison ...")

    try:
        # First, get a list of policies
        resp = client.get(f"{POLICIES_ENDPOINT}?limit=5", timeout=10.0)
        if resp.status_code != 200:
            _status("Policy comparison (list policies)", False, f"status={resp.status_code}")
            return False

        data = resp.json()
        policies = data.get("items", [])

        if len(policies) < 2:
            _status(
                "Policy comparison",
                False,
                f"need at least 2 policies, found {len(policies)}",
            )
            return False

        # Compare first two policies
        left_id = policies[0].get("policy_id")
        right_id = policies[1].get("policy_id")

        resp = client.post(
            f"{POLICIES_ENDPOINT}/compare",
            json={
                "left_policy_id": left_id,
                "right_policy_id": right_id,
            },
            timeout=30.0,
        )

        if resp.status_code == 200:
            comp_data = resp.json()
            comparison_id = comp_data.get("comparison_id", "")
            _status(
                "Policy comparison",
                True,
                f"comparison_id={comparison_id}",
            )
            return True
        else:
            _status(
                "Policy comparison failed",
                False,
                f"status={resp.status_code}",
            )
            return False

    except Exception as exc:
        _status(f"Policy comparison error: {exc}", False)
        return False


# ── Main ───────────────────────────────────────────────────────────────────

def main() -> None:
    """Run the full policy sample sync pipeline."""
    print("=" * 60)
    print("EconEvidence — Policy Sample Sync")
    print("=" * 60)

    results: list[bool] = []

    with httpx.Client() as client:
        # Step 1: Health check
        if not check_api_health(client):
            print("\nAPI is not reachable. Ensure the server is running at", API_BASE)
            sys.exit(1)
        results.append(True)

        # Step 2: Create sample policy sources
        results.append(create_policy_sources(client))

        # Step 3: Register fixture adapters
        results.append(register_fixture_adapters(client))

        # Step 4: Execute dry run
        results.append(execute_dry_run(client))

        # Step 5: Execute formal sync
        results.append(execute_formal_sync(client))

        # Step 6: Import sample policies
        results.append(import_sample_policies(client))

        # Wait for processing
        print("Waiting for policy processing ...")
        time.sleep(5)

        # Step 7: Run metadata extraction
        results.append(run_metadata_extraction(client))

        # Step 8: Run classification
        results.append(run_classification(client))

        # Step 9: Run intensity scoring
        results.append(run_intensity_scoring(client))

        # Step 10: Create policy relations
        results.append(create_policy_relations(client))

        # Step 11: Run policy search
        results.append(run_policy_search(client))

        # Step 12: Run policy comparison
        results.append(run_policy_comparison(client))

    print()
    total = len(results)
    passed = sum(results)
    print(f"Results: {passed}/{total} steps passed.")

    if all(results):
        print("Policy sample sync completed successfully.")
    else:
        print("Some steps failed — check output above.")
        sys.exit(1)


if __name__ == "__main__":
    main()

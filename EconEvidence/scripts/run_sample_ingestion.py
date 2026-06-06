#!/usr/bin/env python3
"""Run sample data ingestion for EconEvidence.

1. Initializes database connection
2. Creates sample sources
3. Imports sample policy via API call
4. Imports sample annual report via API call
5. Imports sample academic paper via API call
6. Waits for processing
7. Executes sample search queries
8. Prints results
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
INGESTION_ENDPOINT = f"{API_BASE}/ingestion"
SEARCH_ENDPOINT = f"{API_BASE}/search"
JOBS_ENDPOINT = f"{API_BASE}/ingestion/jobs"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_SOURCES_PATH = PROJECT_ROOT / "data" / "samples" / "sample_sources.json"

POLL_INTERVAL = 2  # seconds
MAX_POLL_ATTEMPTS = 60  # 2 minutes max wait


def _status(label: str, ok: bool, detail: str = "") -> None:
    tag = "[PASS]" if ok else "[FAIL]"
    msg = f"  {tag} {label}"
    if detail:
        msg += f" — {detail}"
    print(msg)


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


def create_sample_sources(client: httpx.Client) -> bool:
    """Create sample sources via the API."""
    print("Creating sample sources ...")

    if not SAMPLE_SOURCES_PATH.is_file():
        _status("sample_sources.json not found", False)
        return False

    try:
        sources_data = json.loads(SAMPLE_SOURCES_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        _status(f"Failed to read sample_sources.json: {exc}", False)
        return False

    all_ok = True
    for src in sources_data.get("sources", []):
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


def import_sample(client: httpx.Client, sample_type: str) -> str | None:
    """Import a single sample via the API. Returns job_id or None."""
    payload = {"sample_type": sample_type}
    try:
        resp = client.post(f"{INGESTION_ENDPOINT}/samples", json=payload, timeout=30.0)
        if resp.status_code in (200, 201):
            data = resp.json()
            job_ids = data.get("job_ids", [])
            job_id = job_ids[0] if job_ids else data.get("job_id", "")
            _status(f"Sample '{sample_type}' ingestion started", True, f"job_id={job_id}")
            return job_id
        else:
            _status(
                f"Sample '{sample_type}' ingestion failed",
                False,
                f"status={resp.status_code}, body={resp.text[:200]}",
            )
            return None
    except Exception as exc:
        _status(f"Sample '{sample_type}' request error: {exc}", False)
        return None


def wait_for_jobs(client: httpx.Client, job_ids: list[str]) -> bool:
    """Poll until all jobs reach a terminal state."""
    print("Waiting for processing ...")
    terminal_states = {"completed", "failed", "cancelled"}

    for attempt in range(MAX_POLL_ATTEMPTS):
        pending = []
        for job_id in job_ids:
            if not job_id:
                continue
            try:
                resp = client.get(f"{JOBS_ENDPOINT}/{job_id}", timeout=10.0)
                if resp.status_code == 200:
                    job = resp.json()
                    status = job.get("status", "unknown")
                    if status not in terminal_states:
                        pending.append(job_id)
                    elif status == "failed":
                        _status(f"Job {job_id} failed", False, job.get("error_message", ""))
                else:
                    pending.append(job_id)
            except Exception:
                pending.append(job_id)

        if not pending:
            _status("All jobs completed", True)
            return True

        time.sleep(POLL_INTERVAL)

    _status("Timed out waiting for jobs", False, f"pending: {pending}")
    return False


def run_search_queries(client: httpx.Client) -> bool:
    """Execute sample search queries and report results."""
    print("Running sample search queries ...")

    queries = [
        {"query": "数字化转型", "mode": "hybrid", "top_k": 5},
        {"query": "产业政策 制造业", "mode": "hybrid", "top_k": 5},
        {"query": "华远先进制造集团", "mode": "keyword", "top_k": 5},
        {"query": "新能源汽车 供应链", "mode": "hybrid", "top_k": 5},
        {"query": "半导体 融资约束", "mode": "semantic", "top_k": 5},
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
                    f"returned {total} evidence spans",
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


def main() -> None:
    """Run the full sample ingestion pipeline."""
    print("=" * 60)
    print("EconEvidence — Sample Data Ingestion")
    print("=" * 60)

    results: list[bool] = []

    with httpx.Client() as client:
        # Step 1: Health check
        if not check_api_health(client):
            print("\nAPI is not reachable. Ensure the server is running at", API_BASE)
            sys.exit(1)
        results.append(True)

        # Step 2: Create sample sources
        results.append(create_sample_sources(client))

        # Step 3-5: Import samples
        job_ids: list[str] = []
        for sample_type in ["policy", "annual_report", "academic_paper"]:
            job_id = import_sample(client, sample_type)
            results.append(job_id is not None)
            if job_id:
                job_ids.append(job_id)

        # Step 6: Wait for processing
        if job_ids:
            results.append(wait_for_jobs(client, job_ids))
        else:
            _status("No jobs to wait for", False)
            results.append(False)

        # Step 7: Search queries
        results.append(run_search_queries(client))

    print()
    total = len(results)
    passed = sum(results)
    print(f"Results: {passed}/{total} steps passed.")

    if all(results):
        print("Sample ingestion completed successfully.")
    else:
        print("Some steps failed — check output above.")
        sys.exit(1)


if __name__ == "__main__":
    main()

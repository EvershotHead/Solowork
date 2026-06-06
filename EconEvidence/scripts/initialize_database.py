#!/usr/bin/env python3
"""Initialize the EconEvidence database.

1. Connects to the database using DATABASE_URL from the environment.
2. Runs Alembic migrations.
3. Initializes default sources.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
SAMPLE_SOURCES_PATH = PROJECT_ROOT / "data" / "samples" / "sample_sources.json"


def _status(label: str, ok: bool) -> None:
    tag = "[PASS]" if ok else "[FAIL]"
    print(f"  {tag} {label}")


def check_database_url() -> str | None:
    """Return DATABASE_URL or None."""
    url = os.environ.get("DATABASE_URL")
    if url:
        _status(f"DATABASE_URL is set (length={len(url)})", True)
        return url
    _status("DATABASE_URL is not set", False)
    return None


def run_alembic_migrations() -> bool:
    """Run Alembic upgrade head."""
    print("Running Alembic migrations ...")
    try:
        result = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=str(BACKEND_DIR),
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode == 0:
            _status("Alembic upgrade head succeeded", True)
            return True
        else:
            _status(f"Alembic failed:\n{result.stderr}", False)
            return False
    except Exception as exc:
        _status(f"Alembic execution error: {exc}", False)
        return False


def initialize_default_sources() -> bool:
    """Insert default sources from sample_sources.json into the database."""
    print("Initializing default sources ...")

    if not SAMPLE_SOURCES_PATH.is_file():
        _status(f"sample_sources.json not found at {SAMPLE_SOURCES_PATH}", False)
        return False

    try:
        sources_data = json.loads(SAMPLE_SOURCES_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        _status(f"Failed to read sample_sources.json: {exc}", False)
        return False

    # Try to use the application's own infrastructure
    try:
        # Add backend to path so we can import app modules
        sys.path.insert(0, str(BACKEND_DIR))
        from app.core.config import get_settings
        from app.core.database import get_session_factory
        from app.services.sources.registry import SourceRegistry

        settings = get_settings()
        SessionFactory = get_session_factory(settings.DATABASE_URL)

        with SessionFactory() as session:
            registry = SourceRegistry(session=session)
            created = 0
            skipped = 0
            for src in sources_data.get("sources", []):
                existing = registry.get_source_by_name(src["name"])
                if existing is not None:
                    skipped += 1
                    continue
                registry.create_source(**src)
                created += 1
            session.commit()
            _status(
                f"Sources created: {created}, skipped (already exist): {skipped}",
                True,
            )
            return True

    except Exception as exc:
        _status(f"Failed to initialize sources via app: {exc}", False)
        _status("Hint: ensure the backend package is installed and DATABASE_URL is correct", False)
        return False


def main() -> None:
    """Run all initialization steps."""
    print("=" * 60)
    print("EconEvidence — Database Initialization")
    print("=" * 60)

    results: list[bool] = []

    # Step 1: Check database URL
    db_url = check_database_url()
    if db_url is None:
        print("\nCannot proceed without DATABASE_URL. Set it in your environment or .env file.")
        sys.exit(1)
    results.append(True)

    # Step 2: Run migrations
    results.append(run_alembic_migrations())

    # Step 3: Initialize sources
    results.append(initialize_default_sources())

    print()
    if all(results):
        print("Database initialization completed successfully.")
    else:
        print("Some steps failed — check output above.")
        sys.exit(1)


if __name__ == "__main__":
    main()

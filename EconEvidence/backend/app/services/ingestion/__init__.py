"""Ingestion services – file storage, deduplication, versioning, and pipeline."""

from app.services.ingestion.deduplicator import Deduplicator
from app.services.ingestion.file_ingestor import FileIngestor
from app.services.ingestion.pipeline import IngestionPipeline
from app.services.ingestion.storage import StorageService
from app.services.ingestion.url_ingestor import UrlIngestor
from app.services.ingestion.version_service import VersionService

__all__ = [
    "Deduplicator",
    "FileIngestor",
    "IngestionPipeline",
    "StorageService",
    "UrlIngestor",
    "VersionService",
]

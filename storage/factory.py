"""Storage factory for creating appropriate backend based on environment."""

import logging
from functools import lru_cache

from config import settings
from .base import StorageBackend

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_storage() -> StorageBackend:
    """
    Get storage backend based on environment.
    
    Uses LRU cache to return singleton instance.
    
    Returns:
        StorageBackend instance (MinIO for dev, GCS for prod)
    """
    if settings.storage_backend == "minio":
        from .local import MinioStorage
        logger.info("Using MinIO storage backend (local development)")
        return MinioStorage()
    else:
        from .gcs import GCSStorage
        logger.info("Using GCS storage backend (production)")
        return GCSStorage()

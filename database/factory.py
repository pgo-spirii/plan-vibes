"""Database factory for creating appropriate backend based on environment."""

import logging
from functools import lru_cache

from config import settings
from .base import DatabaseBackend

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_database() -> DatabaseBackend:
    """
    Get database backend based on environment.
    
    Uses LRU cache to return singleton instance.
    
    Returns:
        DatabaseBackend instance (PostgreSQL for dev, Firestore for prod)
    """
    if settings.database_backend == "postgres":
        from .postgres import PostgresDatabase
        logger.info("Using PostgreSQL database backend (local development)")
        return PostgresDatabase()
    else:
        from .firestore import FirestoreDatabase
        logger.info("Using Firestore database backend (production)")
        return FirestoreDatabase()

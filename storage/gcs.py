"""Google Cloud Storage backend for production."""

import logging
from typing import Optional

from google.cloud import storage

from config import settings
from .base import StorageBackend

logger = logging.getLogger(__name__)


class GCSStorage(StorageBackend):
    """Google Cloud Storage for production."""

    def __init__(self):
        self.client = storage.Client(project=settings.gcp_project_id)
        self.bucket = self.client.bucket(settings.gcs_bucket)

    def upload(self, file_data: bytes, path: str, content_type: Optional[str] = None) -> str:
        """Upload file to GCS."""
        try:
            blob = self.bucket.blob(path)
            content_type = content_type or "application/octet-stream"
            blob.upload_from_string(file_data, content_type=content_type)
            logger.debug(f"Uploaded to GCS: {path}")
            return f"gs://{settings.gcs_bucket}/{path}"
        except Exception as e:
            logger.error(f"Error uploading to GCS {path}: {e}")
            raise

    def download(self, path: str) -> bytes:
        """Download file from GCS."""
        try:
            blob = self.bucket.blob(path)
            return blob.download_as_bytes()
        except Exception as e:
            logger.error(f"Error downloading from GCS {path}: {e}")
            raise

    def exists(self, path: str) -> bool:
        """Check if file exists in GCS."""
        blob = self.bucket.blob(path)
        return blob.exists()

    def delete(self, path: str) -> None:
        """Delete file from GCS."""
        try:
            blob = self.bucket.blob(path)
            blob.delete()
            logger.debug(f"Deleted from GCS: {path}")
        except Exception as e:
            logger.error(f"Error deleting from GCS {path}: {e}")
            raise

    def get_url(self, path: str) -> str:
        """Get public URL for the file."""
        return f"https://storage.googleapis.com/{settings.gcs_bucket}/{path}"

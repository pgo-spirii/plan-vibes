"""MinIO storage backend for local development."""

import io
import logging
from typing import Optional

from minio import Minio
from minio.error import S3Error

from config import settings
from .base import StorageBackend

logger = logging.getLogger(__name__)


class MinioStorage(StorageBackend):
    """MinIO S3-compatible storage for local development."""

    def __init__(self):
        self.client = Minio(
            endpoint=settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )
        self.bucket = settings.minio_bucket
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        """Create bucket if it doesn't exist."""
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
                logger.info(f"Created bucket: {self.bucket}")
        except S3Error as e:
            logger.error(f"Error ensuring bucket exists: {e}")
            raise

    def upload(self, file_data: bytes, path: str, content_type: Optional[str] = None) -> str:
        """Upload file to MinIO."""
        try:
            content_type = content_type or "application/octet-stream"
            self.client.put_object(
                bucket_name=self.bucket,
                object_name=path,
                data=io.BytesIO(file_data),
                length=len(file_data),
                content_type=content_type,
            )
            logger.debug(f"Uploaded: {path}")
            return f"{self.bucket}/{path}"
        except S3Error as e:
            logger.error(f"Error uploading {path}: {e}")
            raise

    def download(self, path: str) -> bytes:
        """Download file from MinIO."""
        try:
            response = self.client.get_object(self.bucket, path)
            data = response.read()
            response.close()
            response.release_conn()
            return data
        except S3Error as e:
            logger.error(f"Error downloading {path}: {e}")
            raise

    def exists(self, path: str) -> bool:
        """Check if file exists in MinIO."""
        try:
            self.client.stat_object(self.bucket, path)
            return True
        except S3Error:
            return False

    def delete(self, path: str) -> None:
        """Delete file from MinIO."""
        try:
            self.client.remove_object(self.bucket, path)
            logger.debug(f"Deleted: {path}")
        except S3Error as e:
            logger.error(f"Error deleting {path}: {e}")
            raise

    def get_url(self, path: str) -> str:
        """Get URL for the file (presigned for MinIO)."""
        try:
            # Generate presigned URL valid for 1 hour
            from datetime import timedelta
            url = self.client.presigned_get_object(
                self.bucket, path, expires=timedelta(hours=1)
            )
            return url
        except S3Error as e:
            logger.error(f"Error generating URL for {path}: {e}")
            raise

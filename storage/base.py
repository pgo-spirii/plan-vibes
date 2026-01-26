"""Abstract storage interface for local/cloud portability."""

from abc import ABC, abstractmethod
from typing import Optional


class StorageBackend(ABC):
    """Abstract storage interface for local/cloud portability."""

    @abstractmethod
    def upload(self, file_data: bytes, path: str, content_type: Optional[str] = None) -> str:
        """
        Upload file and return the storage path/URL.
        
        Args:
            file_data: Raw file bytes
            path: Destination path in storage (e.g., "boligsiden/12345/abc.jpg")
            content_type: MIME type (e.g., "image/jpeg")
            
        Returns:
            Full storage path or URL
        """
        pass

    @abstractmethod
    def download(self, path: str) -> bytes:
        """
        Download file from storage.
        
        Args:
            path: Storage path
            
        Returns:
            Raw file bytes
        """
        pass

    @abstractmethod
    def exists(self, path: str) -> bool:
        """
        Check if file exists.
        
        Args:
            path: Storage path
            
        Returns:
            True if file exists
        """
        pass

    @abstractmethod
    def delete(self, path: str) -> None:
        """
        Delete file from storage.
        
        Args:
            path: Storage path
        """
        pass

    @abstractmethod
    def get_url(self, path: str) -> str:
        """
        Get public or signed URL for the file.
        
        Args:
            path: Storage path
            
        Returns:
            URL to access the file
        """
        pass

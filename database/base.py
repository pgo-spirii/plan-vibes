"""Abstract database interface for local/cloud portability."""

from abc import ABC, abstractmethod
from typing import Optional

from .models import Property, PropertyImage


class DatabaseBackend(ABC):
    """Abstract database interface."""

    # Property operations
    @abstractmethod
    def save_property(self, property: Property) -> None:
        """Save or update a property."""
        pass

    @abstractmethod
    def get_property(self, property_id: str) -> Optional[Property]:
        """Get property by ID."""
        pass

    @abstractmethod
    def property_exists(self, property_id: str) -> bool:
        """Check if property exists."""
        pass

    # Image operations
    @abstractmethod
    def save_image(self, image: PropertyImage) -> None:
        """Save or update a property image."""
        pass

    @abstractmethod
    def get_image(self, image_id: str) -> Optional[PropertyImage]:
        """Get image by ID."""
        pass

    @abstractmethod
    def get_property_images(self, property_id: str) -> list[PropertyImage]:
        """Get all images for a property."""
        pass

    @abstractmethod
    def get_floor_plans(self, property_id: str) -> list[PropertyImage]:
        """Get floor plan images for a property."""
        pass

    @abstractmethod
    def image_exists(self, image_id: str) -> bool:
        """Check if image exists."""
        pass

    # Batch operations
    @abstractmethod
    def save_property_with_images(
        self, property: Property, images: list[PropertyImage]
    ) -> None:
        """Save property and its images in a transaction."""
        pass

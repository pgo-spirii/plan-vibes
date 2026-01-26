"""Firestore database backend for production."""

import logging
from typing import Optional

from google.cloud import firestore

from config import settings
from .base import DatabaseBackend
from .models import Property, PropertyImage

logger = logging.getLogger(__name__)


class FirestoreDatabase(DatabaseBackend):
    """Google Firestore for production."""

    def __init__(self):
        self.client = firestore.Client(project=settings.gcp_project_id)
        self.properties_collection = self.client.collection("properties")
        self.images_collection = self.client.collection("property_images")

    # Property operations
    def save_property(self, property: Property) -> None:
        """Save or update a property."""
        try:
            self.properties_collection.document(property.id).set(
                property.to_dict(), merge=True
            )
            logger.debug(f"Saved property to Firestore: {property.id}")
        except Exception as e:
            logger.error(f"Error saving property to Firestore {property.id}: {e}")
            raise

    def get_property(self, property_id: str) -> Optional[Property]:
        """Get property by ID."""
        doc = self.properties_collection.document(property_id).get()
        if doc.exists:
            data = doc.to_dict()
            return Property(
                id=data["id"],
                portal=data["portal"],
                url=data["url"],
                address=data.get("address"),
                scraped_at=data.get("scraped_at"),
                metadata=data.get("metadata", {}),
                created_at=data.get("created_at"),
                updated_at=data.get("updated_at"),
            )
        return None

    def property_exists(self, property_id: str) -> bool:
        """Check if property exists."""
        doc = self.properties_collection.document(property_id).get()
        return doc.exists

    # Image operations
    def save_image(self, image: PropertyImage) -> None:
        """Save or update a property image."""
        try:
            self.images_collection.document(image.id).set(
                image.to_dict(), merge=True
            )
            logger.debug(f"Saved image to Firestore: {image.id}")
        except Exception as e:
            logger.error(f"Error saving image to Firestore {image.id}: {e}")
            raise

    def get_image(self, image_id: str) -> Optional[PropertyImage]:
        """Get image by ID."""
        doc = self.images_collection.document(image_id).get()
        if doc.exists:
            return self._doc_to_image(doc.to_dict())
        return None

    def get_property_images(self, property_id: str) -> list[PropertyImage]:
        """Get all images for a property."""
        docs = (
            self.images_collection
            .where("property_id", "==", property_id)
            .stream()
        )
        return [self._doc_to_image(doc.to_dict()) for doc in docs]

    def get_floor_plans(self, property_id: str) -> list[PropertyImage]:
        """Get floor plan images for a property."""
        docs = (
            self.images_collection
            .where("property_id", "==", property_id)
            .where("is_floor_plan", "==", True)
            .stream()
        )
        return [self._doc_to_image(doc.to_dict()) for doc in docs]

    def image_exists(self, image_id: str) -> bool:
        """Check if image exists."""
        doc = self.images_collection.document(image_id).get()
        return doc.exists

    def _doc_to_image(self, data: dict) -> PropertyImage:
        """Convert Firestore document to PropertyImage."""
        return PropertyImage(
            id=data["id"],
            property_id=data["property_id"],
            storage_path=data["storage_path"],
            original_url=data.get("original_url"),
            is_floor_plan=data.get("is_floor_plan", False),
            confidence_score=data.get("confidence_score"),
            classification_method=data.get("classification_method"),
            ocr_text=data.get("ocr_text"),
            classified_at=data.get("classified_at"),
            created_at=data.get("created_at"),
        )

    # Batch operations
    def save_property_with_images(
        self, property: Property, images: list[PropertyImage]
    ) -> None:
        """Save property and its images in a batch."""
        try:
            batch = self.client.batch()
            
            # Add property
            prop_ref = self.properties_collection.document(property.id)
            batch.set(prop_ref, property.to_dict(), merge=True)
            
            # Add images
            for image in images:
                img_ref = self.images_collection.document(image.id)
                batch.set(img_ref, image.to_dict(), merge=True)
            
            batch.commit()
            logger.info(f"Batch saved property {property.id} with {len(images)} images")
        except Exception as e:
            logger.error(f"Error in Firestore batch save for {property.id}: {e}")
            raise

"""PostgreSQL database backend for local development."""

import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from config import settings
from .base import DatabaseBackend
from .models import Property, PropertyImage

logger = logging.getLogger(__name__)


class PostgresDatabase(DatabaseBackend):
    """PostgreSQL database for local development."""

    def __init__(self):
        self.engine = create_engine(settings.database_url)

    def _execute(self, query: str, params: dict = None):
        """Execute a query with optional parameters."""
        with self.engine.connect() as conn:
            result = conn.execute(text(query), params or {})
            conn.commit()
            return result

    def _fetchone(self, query: str, params: dict = None) -> Optional[dict]:
        """Execute query and fetch one result."""
        with self.engine.connect() as conn:
            result = conn.execute(text(query), params or {})
            row = result.fetchone()
            if row:
                return dict(row._mapping)
            return None

    def _fetchall(self, query: str, params: dict = None) -> list[dict]:
        """Execute query and fetch all results."""
        with self.engine.connect() as conn:
            result = conn.execute(text(query), params or {})
            return [dict(row._mapping) for row in result.fetchall()]

    # Property operations
    def save_property(self, property: Property) -> None:
        """Save or update a property using upsert."""
        try:
            query = """
                INSERT INTO properties (id, portal, url, address, scraped_at, metadata, created_at, updated_at)
                VALUES (:id, :portal, :url, :address, :scraped_at, :metadata::jsonb, :created_at, :updated_at)
                ON CONFLICT (id) DO UPDATE SET
                    url = EXCLUDED.url,
                    address = EXCLUDED.address,
                    scraped_at = EXCLUDED.scraped_at,
                    metadata = EXCLUDED.metadata,
                    updated_at = NOW()
            """
            import json
            self._execute(query, {
                "id": property.id,
                "portal": property.portal,
                "url": property.url,
                "address": property.address,
                "scraped_at": property.scraped_at,
                "metadata": json.dumps(property.metadata),
                "created_at": property.created_at,
                "updated_at": datetime.utcnow(),
            })
            logger.debug(f"Saved property: {property.id}")
        except SQLAlchemyError as e:
            logger.error(f"Error saving property {property.id}: {e}")
            raise

    def get_property(self, property_id: str) -> Optional[Property]:
        """Get property by ID."""
        query = "SELECT * FROM properties WHERE id = :id"
        row = self._fetchone(query, {"id": property_id})
        if row:
            return Property(
                id=row["id"],
                portal=row["portal"],
                url=row["url"],
                address=row["address"],
                scraped_at=row["scraped_at"],
                metadata=row["metadata"] or {},
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
        return None

    def property_exists(self, property_id: str) -> bool:
        """Check if property exists."""
        query = "SELECT 1 FROM properties WHERE id = :id"
        return self._fetchone(query, {"id": property_id}) is not None

    # Image operations
    def save_image(self, image: PropertyImage) -> None:
        """Save or update a property image."""
        try:
            query = """
                INSERT INTO property_images 
                    (id, property_id, storage_path, original_url, is_floor_plan, 
                     confidence_score, classification_method, ocr_text, classified_at, created_at)
                VALUES 
                    (:id, :property_id, :storage_path, :original_url, :is_floor_plan,
                     :confidence_score, :classification_method, :ocr_text, :classified_at, :created_at)
                ON CONFLICT (id) DO UPDATE SET
                    is_floor_plan = EXCLUDED.is_floor_plan,
                    confidence_score = EXCLUDED.confidence_score,
                    classification_method = EXCLUDED.classification_method,
                    ocr_text = EXCLUDED.ocr_text,
                    classified_at = EXCLUDED.classified_at
            """
            self._execute(query, {
                "id": image.id,
                "property_id": image.property_id,
                "storage_path": image.storage_path,
                "original_url": image.original_url,
                "is_floor_plan": image.is_floor_plan,
                "confidence_score": image.confidence_score,
                "classification_method": image.classification_method,
                "ocr_text": image.ocr_text,
                "classified_at": image.classified_at,
                "created_at": image.created_at,
            })
            logger.debug(f"Saved image: {image.id}")
        except SQLAlchemyError as e:
            logger.error(f"Error saving image {image.id}: {e}")
            raise

    def get_image(self, image_id: str) -> Optional[PropertyImage]:
        """Get image by ID."""
        query = "SELECT * FROM property_images WHERE id = :id"
        row = self._fetchone(query, {"id": image_id})
        if row:
            return self._row_to_image(row)
        return None

    def get_property_images(self, property_id: str) -> list[PropertyImage]:
        """Get all images for a property."""
        query = "SELECT * FROM property_images WHERE property_id = :property_id"
        rows = self._fetchall(query, {"property_id": property_id})
        return [self._row_to_image(row) for row in rows]

    def get_floor_plans(self, property_id: str) -> list[PropertyImage]:
        """Get floor plan images for a property."""
        query = """
            SELECT * FROM property_images 
            WHERE property_id = :property_id AND is_floor_plan = true
        """
        rows = self._fetchall(query, {"property_id": property_id})
        return [self._row_to_image(row) for row in rows]

    def image_exists(self, image_id: str) -> bool:
        """Check if image exists."""
        query = "SELECT 1 FROM property_images WHERE id = :id"
        return self._fetchone(query, {"id": image_id}) is not None

    def _row_to_image(self, row: dict) -> PropertyImage:
        """Convert database row to PropertyImage."""
        return PropertyImage(
            id=row["id"],
            property_id=row["property_id"],
            storage_path=row["storage_path"],
            original_url=row["original_url"],
            is_floor_plan=row["is_floor_plan"],
            confidence_score=row["confidence_score"],
            classification_method=row["classification_method"],
            ocr_text=row["ocr_text"],
            classified_at=row["classified_at"],
            created_at=row["created_at"],
        )

    # Batch operations
    def save_property_with_images(
        self, property: Property, images: list[PropertyImage]
    ) -> None:
        """Save property and its images in a transaction."""
        try:
            self.save_property(property)
            for image in images:
                self.save_image(image)
            logger.info(f"Saved property {property.id} with {len(images)} images")
        except SQLAlchemyError as e:
            logger.error(f"Error in batch save for {property.id}: {e}")
            raise

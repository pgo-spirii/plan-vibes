"""Image processing pipeline for standalone processing."""

import hashlib
import logging
from datetime import datetime
from typing import Optional

import requests

from classifier import HybridClassifier, ClassificationResult
from database import get_database, PropertyImage
from storage import get_storage

logger = logging.getLogger(__name__)


class ImageProcessor:
    """
    Standalone image processor for reprocessing or batch operations.
    
    Can be used independently of the crawler to:
    - Reprocess images with updated classifier
    - Process images from external sources
    - Batch classify images
    """

    def __init__(self):
        self.storage = get_storage()
        self.database = get_database()
        self.classifier = HybridClassifier()

    def process_image_url(
        self,
        property_id: str,
        image_url: str,
        portal: str = "manual",
    ) -> Optional[PropertyImage]:
        """
        Download and process an image from URL.
        
        Args:
            property_id: Parent property ID
            image_url: URL to download
            portal: Portal name for storage path
            
        Returns:
            PropertyImage record or None if failed
        """
        try:
            # Download
            response = requests.get(image_url, timeout=30)
            response.raise_for_status()
            image_data = response.content
            content_type = response.headers.get("Content-Type", "image/jpeg")
            
            return self.process_image_bytes(
                property_id=property_id,
                image_data=image_data,
                content_type=content_type,
                original_url=image_url,
                portal=portal,
            )
            
        except Exception as e:
            logger.error(f"Error downloading image {image_url}: {e}")
            return None

    def process_image_bytes(
        self,
        property_id: str,
        image_data: bytes,
        content_type: str = "image/jpeg",
        original_url: Optional[str] = None,
        portal: str = "manual",
    ) -> Optional[PropertyImage]:
        """
        Process raw image bytes.
        
        Args:
            property_id: Parent property ID
            image_data: Raw image bytes
            content_type: MIME type
            original_url: Original source URL (optional)
            portal: Portal name for storage path
            
        Returns:
            PropertyImage record or None if failed
        """
        try:
            # Generate IDs
            image_hash = hashlib.sha256(image_data).hexdigest()[:16]
            image_id = f"{property_id}_{image_hash}"
            
            # Check if exists
            if self.database.image_exists(image_id):
                logger.debug(f"Image already processed: {image_id}")
                return self.database.get_image(image_id)
            
            # Determine extension
            ext = "jpg"
            if "png" in content_type:
                ext = "png"
            elif "webp" in content_type:
                ext = "webp"
            
            # Upload to storage
            storage_path = f"{portal}/{property_id}/{image_hash}.{ext}"
            self.storage.upload(image_data, storage_path, content_type)
            
            # Classify
            classification = self.classifier.classify(image_data)
            
            # Create record
            image = PropertyImage(
                id=image_id,
                property_id=property_id,
                storage_path=storage_path,
                original_url=original_url,
                is_floor_plan=classification.is_floor_plan,
                confidence_score=classification.confidence,
                classification_method=classification.method,
                ocr_text=classification.ocr_text,
                classified_at=datetime.utcnow(),
            )
            
            # Save
            self.database.save_image(image)
            
            logger.info(
                f"Processed image {image_id}: "
                f"is_floor_plan={classification.is_floor_plan}, "
                f"confidence={classification.confidence:.3f}, "
                f"method={classification.method}"
            )
            
            return image
            
        except Exception as e:
            logger.error(f"Error processing image: {e}")
            return None

    def reclassify_image(self, image_id: str) -> Optional[PropertyImage]:
        """
        Reclassify an existing image with the current classifier.
        
        Useful when updating the classification model or thresholds.
        
        Args:
            image_id: Image ID to reclassify
            
        Returns:
            Updated PropertyImage or None if failed
        """
        try:
            # Get existing image
            image = self.database.get_image(image_id)
            if not image:
                logger.error(f"Image not found: {image_id}")
                return None
            
            # Download from storage
            image_data = self.storage.download(image.storage_path)
            
            # Reclassify
            classification = self.classifier.classify(image_data)
            
            # Update record
            image.is_floor_plan = classification.is_floor_plan
            image.confidence_score = classification.confidence
            image.classification_method = classification.method
            image.ocr_text = classification.ocr_text
            image.classified_at = datetime.utcnow()
            
            # Save
            self.database.save_image(image)
            
            logger.info(
                f"Reclassified image {image_id}: "
                f"is_floor_plan={classification.is_floor_plan}, "
                f"confidence={classification.confidence:.3f}"
            )
            
            return image
            
        except Exception as e:
            logger.error(f"Error reclassifying image {image_id}: {e}")
            return None

    def classify_only(self, image_data: bytes) -> ClassificationResult:
        """
        Classify an image without storing it.
        
        Useful for testing or one-off classifications.
        
        Args:
            image_data: Raw image bytes
            
        Returns:
            ClassificationResult
        """
        return self.classifier.classify(image_data)

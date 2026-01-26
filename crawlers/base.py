"""Base spider class for property portal crawlers."""

import hashlib
import logging
from abc import abstractmethod
from datetime import datetime
from typing import Any, Generator, Optional

import scrapy
from scrapy.http import Response

from classifier import HybridClassifier, ClassificationResult
from config import settings
from database import get_database, Property, PropertyImage
from storage import get_storage

logger = logging.getLogger(__name__)


class BasePropertySpider(scrapy.Spider):
    """
    Base spider for property portal crawlers.
    
    Subclasses must implement:
    - name: Spider name (e.g., "boligsiden")
    - start_urls: Initial URLs to crawl
    - parse_listing_urls(): Extract property listing URLs from index pages
    - parse_property(): Extract property details and image URLs
    """

    # Override in subclass
    name: str = "base"
    allowed_domains: list[str] = []
    start_urls: list[str] = []
    portal_name: str = "base"

    # Settings
    custom_settings = {
        "DOWNLOAD_DELAY": settings.download_delay,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 2,
        "ROBOTSTXT_OBEY": True,
        "COOKIES_ENABLED": True,
    }

    def __init__(self, limit: Optional[int] = None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.limit = limit
        self.properties_crawled = 0
        
        # Initialize services
        self.storage = get_storage()
        self.database = get_database()
        self.classifier = HybridClassifier()
        
        logger.info(f"Initialized {self.name} spider (limit={limit})")

    def should_stop(self) -> bool:
        """Check if we've reached the crawl limit."""
        if self.limit is None:
            return False
        return self.properties_crawled >= self.limit

    @abstractmethod
    def parse(self, response: Response) -> Generator:
        """
        Parse index page and yield property URLs.
        
        Must be implemented by subclass.
        """
        pass

    @abstractmethod
    def parse_property(self, response: Response) -> Generator:
        """
        Parse property page and extract details + images.
        
        Must be implemented by subclass.
        """
        pass

    def process_property(
        self,
        listing_id: str,
        url: str,
        address: Optional[str],
        metadata: dict[str, Any],
        image_urls: list[str],
    ) -> None:
        """
        Process a property: save to database, download images, classify.
        
        Args:
            listing_id: Unique ID from the portal
            url: Property listing URL
            address: Property address
            metadata: Additional property data (price, size, etc.)
            image_urls: List of image URLs to download
        """
        property_id = f"{self.portal_name}_{listing_id}"
        
        # Check if already processed
        if self.database.property_exists(property_id):
            logger.debug(f"Property already exists: {property_id}")
            return
        
        # Create property record
        property_obj = Property(
            id=property_id,
            portal=self.portal_name,
            url=url,
            address=address,
            scraped_at=datetime.utcnow(),
            metadata=metadata,
        )
        
        # Process images
        images = []
        for image_url in image_urls:
            try:
                image_result = self.process_image(property_id, image_url)
                if image_result:
                    images.append(image_result)
            except Exception as e:
                logger.error(f"Error processing image {image_url}: {e}")
        
        # Save property with images
        self.database.save_property_with_images(property_obj, images)
        self.properties_crawled += 1
        
        floor_plans = [img for img in images if img.is_floor_plan]
        logger.info(
            f"Processed {property_id}: {len(images)} images, "
            f"{len(floor_plans)} floor plans"
        )

    def process_image(
        self, property_id: str, image_url: str
    ) -> Optional[PropertyImage]:
        """
        Download, classify, and store an image.
        
        Args:
            property_id: Parent property ID
            image_url: URL to download image from
            
        Returns:
            PropertyImage record or None if failed
        """
        try:
            # Download image
            import requests
            response = requests.get(image_url, timeout=30)
            response.raise_for_status()
            image_data = response.content
            
            # Generate image ID from content hash
            image_hash = hashlib.sha256(image_data).hexdigest()[:16]
            image_id = f"{property_id}_{image_hash}"
            
            # Check if already processed
            if self.database.image_exists(image_id):
                logger.debug(f"Image already exists: {image_id}")
                return None
            
            # Determine content type
            content_type = response.headers.get("Content-Type", "image/jpeg")
            
            # Determine file extension
            ext = "jpg"
            if "png" in content_type:
                ext = "png"
            elif "webp" in content_type:
                ext = "webp"
            
            # Upload to storage
            storage_path = f"{self.portal_name}/{property_id}/{image_hash}.{ext}"
            self.storage.upload(image_data, storage_path, content_type)
            
            # Classify image
            classification = self.classifier.classify(image_data)
            
            # Create image record
            return PropertyImage(
                id=image_id,
                property_id=property_id,
                storage_path=storage_path,
                original_url=image_url,
                is_floor_plan=classification.is_floor_plan,
                confidence_score=classification.confidence,
                classification_method=classification.method,
                ocr_text=classification.ocr_text,
                classified_at=datetime.utcnow(),
            )
            
        except Exception as e:
            logger.error(f"Error processing image {image_url}: {e}")
            return None

    def generate_image_id(self, image_data: bytes) -> str:
        """Generate unique ID from image content hash."""
        return hashlib.sha256(image_data).hexdigest()[:16]

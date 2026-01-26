"""Data models for properties and images."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class Property:
    """Property listing model."""
    
    id: str  # Format: {portal}_{listing_id}
    portal: str
    url: str
    address: Optional[str] = None
    scraped_at: datetime = field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for database storage."""
        return {
            "id": self.id,
            "portal": self.portal,
            "url": self.url,
            "address": self.address,
            "scraped_at": self.scraped_at.isoformat() if self.scraped_at else None,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


@dataclass
class PropertyImage:
    """Property image model with floor plan classification."""
    
    id: str  # Hash of image content or URL
    property_id: str
    storage_path: str
    original_url: Optional[str] = None
    is_floor_plan: bool = False
    confidence_score: Optional[float] = None
    classification_method: Optional[str] = None  # "floorplan_validator", "ocr_confirmed", "uncertain"
    ocr_text: Optional[str] = None
    classified_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for database storage."""
        return {
            "id": self.id,
            "property_id": self.property_id,
            "storage_path": self.storage_path,
            "original_url": self.original_url,
            "is_floor_plan": self.is_floor_plan,
            "confidence_score": self.confidence_score,
            "classification_method": self.classification_method,
            "ocr_text": self.ocr_text,
            "classified_at": self.classified_at.isoformat() if self.classified_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

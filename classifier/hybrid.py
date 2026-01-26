"""Hybrid classifier combining FloorplanValidator and Tesseract OCR."""

import logging
from dataclasses import dataclass
from typing import Literal, Optional

from config import settings
from .floorplan_validator import FloorplanValidator
from .ocr_detector import OCRDetector

logger = logging.getLogger(__name__)

ClassificationMethod = Literal["floorplan_validator", "ocr_confirmed", "ocr_rejected", "uncertain"]


@dataclass
class ClassificationResult:
    """Result from hybrid classification."""
    
    is_floor_plan: bool
    confidence: float
    method: ClassificationMethod
    ocr_text: Optional[str] = None
    ocr_room_terms: Optional[list[str]] = None
    ocr_dimensions_count: int = 0


class HybridClassifier:
    """
    Hybrid classifier using FloorplanValidator + Tesseract OCR.
    
    Strategy:
    1. Run FloorplanValidator (always - it's free and fast)
    2. If confidence is high (>0.7), trust it
    3. If confidence is low (<0.3), trust it
    4. If uncertain (0.3-0.7), use OCR to detect Danish room labels
    """

    def __init__(self):
        self.floorplan_validator = FloorplanValidator()
        self.ocr_detector = OCRDetector()
        self.high_threshold = settings.floorplan_confidence_threshold_high
        self.low_threshold = settings.floorplan_confidence_threshold_low

    def classify(self, image_data: bytes) -> ClassificationResult:
        """
        Classify an image as floor plan or not.
        
        Args:
            image_data: Raw image bytes
            
        Returns:
            ClassificationResult with classification details
        """
        # Stage 1: FloorplanValidator (always runs - free)
        fv_result = self.floorplan_validator.classify(image_data)
        
        # High confidence - trust FloorplanValidator
        if fv_result.confidence > self.high_threshold:
            logger.debug(
                f"High confidence ({fv_result.confidence:.3f}), "
                f"trusting FloorplanValidator: is_floorplan={fv_result.is_floorplan}"
            )
            return ClassificationResult(
                is_floor_plan=fv_result.is_floorplan,
                confidence=fv_result.confidence,
                method="floorplan_validator",
            )
        
        # Low confidence that it IS a floorplan - trust rejection
        if fv_result.confidence < self.low_threshold and not fv_result.is_floorplan:
            logger.debug(
                f"High confidence it's NOT a floorplan ({1 - fv_result.confidence:.3f}), "
                f"trusting FloorplanValidator rejection"
            )
            return ClassificationResult(
                is_floor_plan=False,
                confidence=1 - fv_result.confidence,
                method="floorplan_validator",
            )
        
        # Stage 2: OCR for uncertain cases
        logger.debug(
            f"Uncertain classification ({fv_result.confidence:.3f}), running OCR"
        )
        ocr_result = self.ocr_detector.analyze(image_data)
        
        # If OCR finds floor plan indicators, boost confidence
        if ocr_result.has_floor_plan_indicators:
            final_confidence = min(
                fv_result.confidence + ocr_result.confidence_boost, 
                0.95
            )
            logger.debug(
                f"OCR confirmed floor plan indicators, "
                f"boosted confidence to {final_confidence:.3f}"
            )
            return ClassificationResult(
                is_floor_plan=True,
                confidence=final_confidence,
                method="ocr_confirmed",
                ocr_text=ocr_result.text[:500] if ocr_result.text else None,
                ocr_room_terms=ocr_result.room_terms_found,
                ocr_dimensions_count=len(ocr_result.dimensions_found),
            )
        
        # OCR found no indicators - lower confidence or reject
        if fv_result.is_floorplan:
            # Model thought it was a floorplan but OCR found nothing
            # Reduce confidence
            final_confidence = max(fv_result.confidence - 0.2, 0.3)
            logger.debug(
                f"OCR found no indicators, reducing confidence to {final_confidence:.3f}"
            )
            return ClassificationResult(
                is_floor_plan=final_confidence > 0.5,
                confidence=final_confidence if final_confidence > 0.5 else 1 - final_confidence,
                method="ocr_rejected" if final_confidence <= 0.5 else "uncertain",
            )
        else:
            # Model didn't think it was a floorplan, OCR confirms
            return ClassificationResult(
                is_floor_plan=False,
                confidence=1 - fv_result.confidence,
                method="floorplan_validator",
            )

    def classify_batch(
        self, images: list[bytes]
    ) -> list[ClassificationResult]:
        """
        Classify multiple images.
        
        Args:
            images: List of raw image bytes
            
        Returns:
            List of ClassificationResult
        """
        return [self.classify(image_data) for image_data in images]

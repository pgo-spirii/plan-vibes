"""FloorplanValidator model wrapper using HuggingFace transformers."""

import io
import logging
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional

from PIL import Image
from transformers import pipeline

logger = logging.getLogger(__name__)

MODEL_NAME = "acd20000/FloorplanValidator"


@dataclass
class FloorplanValidatorResult:
    """Result from FloorplanValidator model."""
    
    is_floorplan: bool
    confidence: float
    raw_scores: dict[str, float]


@lru_cache(maxsize=1)
def get_classifier():
    """
    Get cached FloorplanValidator pipeline.
    
    Uses LRU cache to load model only once.
    """
    logger.info(f"Loading FloorplanValidator model: {MODEL_NAME}")
    return pipeline("image-classification", model=MODEL_NAME)


class FloorplanValidator:
    """Wrapper for the FloorplanValidator HuggingFace model."""

    def __init__(self):
        self.classifier = get_classifier()

    def classify(self, image_data: bytes) -> FloorplanValidatorResult:
        """
        Classify an image as floorplan or non-floorplan.
        
        Args:
            image_data: Raw image bytes (JPEG, PNG, etc.)
            
        Returns:
            FloorplanValidatorResult with classification and confidence
        """
        try:
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(image_data))
            
            # Convert to RGB if necessary (model expects RGB)
            if image.mode != "RGB":
                image = image.convert("RGB")
            
            # Run classification
            results = self.classifier(image)
            
            # Parse results
            # Results format: [{'label': 'floorplan', 'score': 0.95}, {'label': 'non-floorplan', 'score': 0.05}]
            raw_scores = {r["label"]: r["score"] for r in results}
            
            # Determine if it's a floorplan
            floorplan_score = raw_scores.get("floorplan", 0)
            non_floorplan_score = raw_scores.get("non-floorplan", 0)
            
            is_floorplan = floorplan_score > non_floorplan_score
            confidence = floorplan_score if is_floorplan else non_floorplan_score
            
            logger.debug(
                f"FloorplanValidator: is_floorplan={is_floorplan}, "
                f"confidence={confidence:.3f}, scores={raw_scores}"
            )
            
            return FloorplanValidatorResult(
                is_floorplan=is_floorplan,
                confidence=confidence,
                raw_scores=raw_scores,
            )
            
        except Exception as e:
            logger.error(f"Error in FloorplanValidator classification: {e}")
            raise

    def classify_batch(
        self, images: list[bytes], batch_size: int = 8
    ) -> list[FloorplanValidatorResult]:
        """
        Classify multiple images in batches.
        
        Args:
            images: List of raw image bytes
            batch_size: Number of images to process at once
            
        Returns:
            List of FloorplanValidatorResult
        """
        results = []
        for image_data in images:
            results.append(self.classify(image_data))
        return results

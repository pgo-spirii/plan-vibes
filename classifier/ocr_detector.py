"""Tesseract OCR-based floor plan detection using Danish room labels."""

import io
import logging
import re
from dataclasses import dataclass

import pytesseract
from PIL import Image

logger = logging.getLogger(__name__)

# Danish room and architectural terms commonly found on floor plans
DANISH_ROOM_TERMS = {
    # Rooms
    "stue",          # living room
    "værelse",       # room
    "soveværelse",   # bedroom
    "køkken",        # kitchen
    "bad",           # bathroom
    "badeværelse",   # bathroom
    "toilet",        # toilet
    "entre",         # entrance
    "gang",          # hallway
    "kontor",        # office
    "bryggers",      # utility room
    "kælder",        # basement
    "alrum",         # common room
    "spisestue",     # dining room
    "soverum",       # sleeping room
    "garderoberum",  # wardrobe room
    "vaskerum",      # laundry room
    "kammer",        # small room
    "loft",          # attic
    "terrasse",      # terrace
    "altan",         # balcony
    "garage",        # garage
    "carport",       # carport
    "depot",         # storage
    "opbevaring",    # storage
    "hob/emhætte",   # hob/hood
    "wc",            # toilet
}

# Additional architectural terms
ARCHITECTURAL_TERMS = {
    "etage",         # floor/level
    "plan",          # plan
    "plantegning",   # floor plan
    "grundplan",     # ground plan
    "stuen",         # ground floor
    "1. sal",        # 1st floor
    "2. sal",        # 2nd floor
    "kælder",        # basement
}

# Regex pattern for dimensions (e.g., "3,5 x 4,2", "12 m²", "15 kvm")
DIMENSION_PATTERN = re.compile(
    r"\d+[,.]?\d*\s*[mx×]\s*\d+[,.]?\d*"  # 3,5 x 4,2 or 3.5 x 4.2
    r"|\d+[,.]?\d*\s*m²"                    # 12 m² or 12.5 m²
    r"|\d+[,.]?\d*\s*kvm"                   # 15 kvm
    r"|\d+[,.]?\d*\s*m2",                   # 12 m2
    re.IGNORECASE
)


@dataclass
class OCRResult:
    """Result from OCR analysis."""
    
    text: str
    room_terms_found: list[str]
    architectural_terms_found: list[str]
    dimensions_found: list[str]
    has_floor_plan_indicators: bool
    confidence_boost: float  # Additional confidence to add if indicators found


class OCRDetector:
    """Tesseract OCR-based floor plan detection."""

    def __init__(self, lang: str = "dan+eng"):
        """
        Initialize OCR detector.
        
        Args:
            lang: Tesseract language code (default: Danish + English)
        """
        self.lang = lang
        self._verify_tesseract()

    def _verify_tesseract(self) -> None:
        """Verify Tesseract is installed and Danish language is available."""
        try:
            version = pytesseract.get_tesseract_version()
            logger.info(f"Tesseract version: {version}")
            
            # Check available languages
            langs = pytesseract.get_languages()
            if "dan" not in langs:
                logger.warning(
                    "Danish language pack not found. "
                    "Install with: apt-get install tesseract-ocr-dan"
                )
        except Exception as e:
            logger.error(f"Tesseract not properly installed: {e}")
            raise

    def extract_text(self, image_data: bytes) -> str:
        """
        Extract text from image using Tesseract OCR.
        
        Args:
            image_data: Raw image bytes
            
        Returns:
            Extracted text
        """
        try:
            image = Image.open(io.BytesIO(image_data))
            
            # Convert to RGB if necessary
            if image.mode != "RGB":
                image = image.convert("RGB")
            
            # Run OCR
            text = pytesseract.image_to_string(image, lang=self.lang)
            return text.lower()
            
        except Exception as e:
            logger.error(f"Error extracting text with OCR: {e}")
            return ""

    def analyze(self, image_data: bytes) -> OCRResult:
        """
        Analyze image for floor plan indicators using OCR.
        
        Args:
            image_data: Raw image bytes
            
        Returns:
            OCRResult with analysis
        """
        text = self.extract_text(image_data)
        
        # Find room terms
        room_terms_found = [
            term for term in DANISH_ROOM_TERMS
            if term in text
        ]
        
        # Find architectural terms
        architectural_terms_found = [
            term for term in ARCHITECTURAL_TERMS
            if term in text
        ]
        
        # Find dimensions
        dimensions_found = DIMENSION_PATTERN.findall(text)
        
        # Determine if this looks like a floor plan
        has_floor_plan_indicators = (
            len(room_terms_found) >= 2 or
            (len(room_terms_found) >= 1 and len(dimensions_found) >= 1) or
            len(architectural_terms_found) >= 1
        )
        
        # Calculate confidence boost
        confidence_boost = 0.0
        if room_terms_found:
            confidence_boost += min(len(room_terms_found) * 0.1, 0.3)
        if dimensions_found:
            confidence_boost += min(len(dimensions_found) * 0.05, 0.15)
        if architectural_terms_found:
            confidence_boost += 0.1
        
        logger.debug(
            f"OCR analysis: rooms={room_terms_found}, "
            f"architectural={architectural_terms_found}, "
            f"dimensions={len(dimensions_found)}, "
            f"boost={confidence_boost:.2f}"
        )
        
        return OCRResult(
            text=text,
            room_terms_found=room_terms_found,
            architectural_terms_found=architectural_terms_found,
            dimensions_found=dimensions_found,
            has_floor_plan_indicators=has_floor_plan_indicators,
            confidence_boost=confidence_boost,
        )

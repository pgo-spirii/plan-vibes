"""Tests for the floor plan classifier."""

import pytest
from unittest.mock import Mock, patch

from classifier.ocr_detector import OCRDetector, DANISH_ROOM_TERMS


class TestOCRDetector:
    """Tests for OCR-based floor plan detection."""

    def test_danish_room_terms_defined(self):
        """Verify Danish room terms are defined."""
        assert len(DANISH_ROOM_TERMS) > 10
        assert "stue" in DANISH_ROOM_TERMS
        assert "køkken" in DANISH_ROOM_TERMS
        assert "soveværelse" in DANISH_ROOM_TERMS

    def test_analyze_with_room_terms(self):
        """Test OCR analysis with room terms in text."""
        detector = OCRDetector.__new__(OCRDetector)
        detector.lang = "dan+eng"
        
        # Mock extract_text to return text with room terms
        with patch.object(detector, 'extract_text') as mock_extract:
            mock_extract.return_value = "stue 25m² køkken 15m² værelse"
            
            result = detector.analyze(b"fake_image_data")
            
            assert result.has_floor_plan_indicators
            assert "stue" in result.room_terms_found
            assert "køkken" in result.room_terms_found
            assert result.confidence_boost > 0

    def test_analyze_without_room_terms(self):
        """Test OCR analysis without room terms."""
        detector = OCRDetector.__new__(OCRDetector)
        detector.lang = "dan+eng"
        
        with patch.object(detector, 'extract_text') as mock_extract:
            mock_extract.return_value = "beautiful living room with sea view"
            
            result = detector.analyze(b"fake_image_data")
            
            assert not result.has_floor_plan_indicators
            assert len(result.room_terms_found) == 0

    def test_dimension_detection(self):
        """Test detection of dimension patterns."""
        detector = OCRDetector.__new__(OCRDetector)
        detector.lang = "dan+eng"
        
        with patch.object(detector, 'extract_text') as mock_extract:
            mock_extract.return_value = "stue 3,5 x 4,2 m 25 m² bad 8 kvm"
            
            result = detector.analyze(b"fake_image_data")
            
            assert len(result.dimensions_found) >= 2
            assert result.has_floor_plan_indicators


class TestHybridClassifier:
    """Tests for the hybrid classifier."""

    def test_high_confidence_trusts_model(self):
        """High confidence from FloorplanValidator should be trusted."""
        from classifier.hybrid import HybridClassifier
        from classifier.floorplan_validator import FloorplanValidatorResult
        
        classifier = HybridClassifier.__new__(HybridClassifier)
        classifier.high_threshold = 0.7
        classifier.low_threshold = 0.3
        
        # Mock the validators
        classifier.floorplan_validator = Mock()
        classifier.floorplan_validator.classify.return_value = FloorplanValidatorResult(
            is_floorplan=True,
            confidence=0.95,
            raw_scores={"floorplan": 0.95, "non-floorplan": 0.05}
        )
        classifier.ocr_detector = Mock()
        
        result = classifier.classify(b"fake_image")
        
        assert result.is_floor_plan
        assert result.confidence == 0.95
        assert result.method == "floorplan_validator"
        # OCR should not be called for high confidence
        classifier.ocr_detector.analyze.assert_not_called()

    def test_uncertain_uses_ocr(self):
        """Uncertain classification should use OCR."""
        from classifier.hybrid import HybridClassifier
        from classifier.floorplan_validator import FloorplanValidatorResult
        from classifier.ocr_detector import OCRResult
        
        classifier = HybridClassifier.__new__(HybridClassifier)
        classifier.high_threshold = 0.7
        classifier.low_threshold = 0.3
        
        # Mock uncertain FloorplanValidator result
        classifier.floorplan_validator = Mock()
        classifier.floorplan_validator.classify.return_value = FloorplanValidatorResult(
            is_floorplan=True,
            confidence=0.55,
            raw_scores={"floorplan": 0.55, "non-floorplan": 0.45}
        )
        
        # Mock OCR finding floor plan indicators
        classifier.ocr_detector = Mock()
        classifier.ocr_detector.analyze.return_value = OCRResult(
            text="stue køkken bad",
            room_terms_found=["stue", "køkken", "bad"],
            architectural_terms_found=[],
            dimensions_found=["25 m²"],
            has_floor_plan_indicators=True,
            confidence_boost=0.3,
        )
        
        result = classifier.classify(b"fake_image")
        
        assert result.is_floor_plan
        assert result.method == "ocr_confirmed"
        assert result.confidence > 0.55  # Should be boosted
        classifier.ocr_detector.analyze.assert_called_once()

import os
import cv2
import numpy as np
from PIL import Image
from typing import Dict, Any, List, Tuple

CATEGORY_LABELS = {
    "pothole": {
        "en": "Broken Road / Pothole",
        "kn": "ರಸ್ತೆ ಗುಂಡಿ / ಹಾನಿಯಾದ ರಸ್ತೆ",
        "icon": "🛣️",
        "default_severity": 75.0,
        "default_safety": 80.0
    },
    "garbage": {
        "en": "Garbage Problem / Overflowing Bin",
        "kn": "ಕಸದ ರಾಶಿ / ತುಂಬಿ ತುಳುಕುತ್ತಿರುವ ಕಸದ ತೊಟ್ಟಿ",
        "icon": "🗑️",
        "default_severity": 65.0,
        "default_safety": 50.0
    },
    "streetlight": {
        "en": "Streetlight Not Working / Damaged",
        "kn": "ಬೀದಿ ದೀಪ ಕೆಲಸ ಮಾಡುತ್ತಿಲ್ಲ / ಹಾಳಾಗಿದೆ",
        "icon": "💡",
        "default_severity": 55.0,
        "default_safety": 70.0
    },
    "water_leak": {
        "en": "Water Pipe Leakage / Overflow",
        "kn": "ನೀರಿನ ಪೈಪ್ ಸೋರಿಕೆ / ನೀರು ವ್ಯರ್ಥ",
        "icon": "💧",
        "default_severity": 70.0,
        "default_safety": 45.0
    },
    "other": {
        "en": "Other Civic Issue",
        "kn": "ಇತರ ಸಾರ್ವಜನಿಕ ಸಮಸ್ಯೆ",
        "icon": "⚠️",
        "default_severity": 45.0,
        "default_safety": 40.0
    }
}

from typing import Dict, Any
from app.services.image_classifier import (
    CATEGORY_LABELS,
    CivicVisionClassifierService,
    image_classifier_service
)

class CivicIssueClassifier:
    """
    Backwards-compatible adapter for CivicVisionClassifierService.
    """

    @staticmethod
    def assess_quality(image_bgr):
        return CivicVisionClassifierService.assess_quality(image_bgr)

    @classmethod
    def classify_image(cls, image_path: str) -> Dict[str, Any]:
        try:
            return image_classifier_service.classify_file(image_path)
        except Exception as e:
            return cls._fallback_response("other", 0.3, str(e))

    @staticmethod
    def _fallback_response(category: str, confidence: float, reason: str) -> Dict[str, Any]:
        meta = CATEGORY_LABELS.get(category, CATEGORY_LABELS["other"])
        return {
            "predicted_category": category,
            "category_label_en": meta["en"],
            "category_label_kn": meta["kn"],
            "confidence": confidence,
            "detected_features": ["General civic report"],
            "image_quality": "good",
            "quality_score": 100.0,
            "quality_advice": reason,
            "estimated_severity": 50.0,
            "estimated_safety_risk": 50.0,
            "suggested_description": "Public issue requiring municipal review.",
            "is_actionable": True,
            "model_name": image_classifier_service.model_name,
            "model_version": image_classifier_service.model_version,
            "limitations": "Fallback classification used due to processing error."
        }

classifier = CivicIssueClassifier()


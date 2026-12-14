import io
import uuid
import pytest
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient
from app.main import app
from app.services.image_classifier import CivicVisionClassifierService

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

def create_image_bytes(format="JPEG", size=(200, 200), color=(100, 100, 100), draw_pattern=None) -> bytes:
    """Helper to generate in-memory synthetic images with optional visual patterns."""
    img = Image.new("RGB", size, color=color)
    if draw_pattern == "pothole":
        # Draw dark cavity with rough edges
        draw = ImageDraw.Draw(img)
        draw.ellipse([50, 50, 150, 150], fill=(20, 20, 20))
        for i in range(10):
            draw.line([(40 + i * 10, 40), (60 + i * 10, 160)], fill=(10, 10, 10), width=2)
    elif draw_pattern == "garbage":
        # Draw colorful scattered blocks
        draw = ImageDraw.Draw(img)
        colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255), (0, 255, 255)]
        for i, col in enumerate(colors):
            x = 20 + (i % 3) * 50
            y = 20 + (i // 3) * 60
            draw.rectangle([x, y, x + 40, y + 40], fill=col)
    elif draw_pattern == "water_leak":
        # Draw bright specular area and blue pool
        draw = ImageDraw.Draw(img)
        draw.rectangle([30, 80, 170, 170], fill=(0, 150, 220))
        draw.ellipse([80, 100, 120, 140], fill=(245, 245, 250))
    elif draw_pattern == "streetlight":
        # Draw vertical post and top bright luminaire
        draw = ImageDraw.Draw(img)
        draw.rectangle([95, 30, 105, 190], fill=(230, 230, 230))
        draw.ellipse([85, 20, 115, 50], fill=(255, 255, 240))
        
    buf = io.BytesIO()
    img.save(buf, format=format)
    return buf.getvalue()

@pytest.fixture(scope="module")
def citizen_token(client):
    email = f"ai_citizen_{uuid.uuid4().hex[:6]}@example.com"
    res = client.post("/api/auth/register", json={
        "full_name": "AI Test Citizen",
        "email": email,
        "password": "Password123!",
        "confirm_password": "Password123!"
    })
    assert res.status_code == 201
    return res.json()["access_token"]


# ==================== TEST 1: UNAUTHORIZED API ACCESS ====================
def test_classify_image_unauthorized(client):
    """Calling /api/ai/classify-image without token returns 401 Unauthorized."""
    img_data = create_image_bytes(draw_pattern="pothole")
    files = {"file": ("test.jpg", img_data, "image/jpeg")}
    res = client.post("/api/ai/classify-image", files=files)
    assert res.status_code == 401
    assert "detail" in res.json()


# ==================== TEST 2: VALID IMAGE UPLOAD & CLASSIFICATION ====================
def test_classify_image_valid_upload(client, citizen_token):
    """Authenticated user uploads valid image and receives structured predictions."""
    headers = {"Authorization": f"Bearer {citizen_token}"}
    img_data = create_image_bytes(draw_pattern="pothole")
    files = {"file": ("pothole_sample.jpg", img_data, "image/jpeg")}

    res = client.post("/api/ai/classify-image", headers=headers, files=files)
    assert res.status_code == 200
    data = res.json()

    assert "predicted_category" in data
    assert data["predicted_category"] in ["pothole", "garbage", "water_leak", "streetlight", "other"]
    assert "confidence" in data
    assert 0.0 <= data["confidence"] <= 1.0
    assert "model_name" in data
    assert "model_version" in data
    assert "detected_features" in data
    assert isinstance(data["detected_features"], list)
    assert len(data["detected_features"]) > 0
    assert "image_quality" in data
    assert "is_actionable" in data
    assert "limitations" in data
    assert len(data["limitations"]) > 10


# ==================== TEST 3: UNSUPPORTED FILE TYPE ====================
def test_classify_image_unsupported_file_type(client, citizen_token):
    """Uploading unsupported format (e.g. .txt or .pdf) returns 400 Bad Request."""
    headers = {"Authorization": f"Bearer {citizen_token}"}
    fake_txt = b"This is a text document, not an image."
    files = {"file": ("notes.txt", fake_txt, "text/plain")}

    res = client.post("/api/ai/classify-image", headers=headers, files=files)
    assert res.status_code == 400
    assert "Unsupported image format" in res.json()["detail"]


# ==================== TEST 4: CORRUPTED IMAGE ====================
def test_classify_image_corrupted(client, citizen_token):
    """Uploading corrupted or invalid bytes disguised with .jpg extension returns 400."""
    headers = {"Authorization": f"Bearer {citizen_token}"}
    corrupted_bytes = b"\xFF\xD8\xFF\xE0\x00\x10JFIF\x00bad_random_junk_data_not_valid_image"
    files = {"file": ("broken.jpg", corrupted_bytes, "image/jpeg")}

    res = client.post("/api/ai/classify-image", headers=headers, files=files)
    assert res.status_code == 400
    detail = res.json()["detail"]
    assert "Corrupted or unreadable image" in detail or "valid" in detail.lower()


# ==================== TEST 5: OVERSIZED IMAGE ====================
def test_classify_image_oversized(client, citizen_token):
    """Uploading an image larger than MAX_IMAGE_SIZE_MB returns 400 Bad Request."""
    headers = {"Authorization": f"Bearer {citizen_token}"}
    # Create dummy bytes > 10MB
    oversized_data = b"0" * (10 * 1024 * 1024 + 1024)
    files = {"file": ("giant.jpg", oversized_data, "image/jpeg")}

    res = client.post("/api/ai/classify-image", headers=headers, files=files)
    assert res.status_code == 400
    assert "exceeds maximum upload size of 5 MB" in res.json()["detail"]


# ==================== TEST 6: LOW-CONFIDENCE AMBIGUOUS IMAGE ====================
def test_classify_image_low_confidence(client, citizen_token):
    """A completely blank or flat gray image returns lower confidence or 'other' category."""
    headers = {"Authorization": f"Bearer {citizen_token}"}
    # Completely flat gray 50x50 image with no features or edges
    blank_data = create_image_bytes(size=(50, 50), color=(128, 128, 128))
    files = {"file": ("blank.jpg", blank_data, "image/jpeg")}

    res = client.post("/api/ai/classify-image", headers=headers, files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["predicted_category"] == "other"
    assert data["confidence"] <= 0.60


# ==================== TEST 7: SERVICE MODEL INTERFACE & VALIDATION ====================
def test_service_validation_rules():
    """Unit test service-level input validation and extensible interface."""
    service = CivicVisionClassifierService()
    assert service.model_name
    assert service.model_version

    with pytest.raises(ValueError, match="Empty image data"):
        service.classify(b"")

    with pytest.raises(ValueError, match="Corrupted or unreadable"):
        service.classify(b"random bytes not an image", "test.jpg")


# ==================== TEST 8: COMPLAINT SUBMISSION ACCEPTING SUGGESTION ====================
def test_complaint_submission_accepting_ai_prediction(client, citizen_token):
    """
    Citizen classifies photo, accepts the AI suggested category,
    and the final complaint stores the AI metadata with ai_suggestion_accepted=True.
    """
    headers = {"Authorization": f"Bearer {citizen_token}"}
    img_data = create_image_bytes(draw_pattern="pothole")

    # 1. Run AI Classification
    ai_res = client.post(
        "/api/ai/classify-image",
        headers=headers,
        files={"file": ("road_damage.jpg", img_data, "image/jpeg")}
    )
    assert ai_res.status_code == 200
    ai_data = ai_res.json()
    predicted_cat = ai_data["predicted_category"]
    confidence = ai_data["confidence"]
    model_name = ai_data["model_name"]

    # 2. Citizen accepts the AI suggestion
    complaint_payload = {
        "category": predicted_cat,
        "title": "Road crater on Main Street",
        "description": "Deep depression in the road surface causing traffic hazard.",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "address": "MG Road, Bangalore",
        "image_url": ai_data.get("image_url"),
        "ai_category": predicted_cat,
        "ai_confidence": confidence,
        "ai_model": model_name,
        "ai_suggestion_accepted": True,
        "allow_duplicate_submission": True
    }

    create_res = client.post("/api/complaints", headers=headers, json=complaint_payload)
    assert create_res.status_code == 201
    created = create_res.json()

    assert created["category"] == predicted_cat
    assert created["ai_category"] == predicted_cat
    assert created["ai_confidence"] == confidence
    assert created["ai_model"] == model_name
    assert created["ai_suggestion_accepted"] is True


# ==================== TEST 9: COMPLAINT SUBMISSION CHANGING SUGGESTION ====================
def test_complaint_submission_changing_ai_prediction(client, citizen_token):
    """
    Citizen receives AI suggestion 'garbage', but manually chooses 'streetlight'.
    Citizen selection remains strictly authoritative, and ai_suggestion_accepted=False is saved.
    """
    headers = {"Authorization": f"Bearer {citizen_token}"}

    complaint_payload = {
        "category": "streetlight",  # Citizen manual override
        "title": "Damaged pole with wire spark",
        "description": "Streetlight pole bent after storm.",
        "latitude": 12.9800,
        "longitude": 77.6000,
        "address": "Brigade Road, Bangalore",
        "ai_category": "garbage",  # AI originally predicted garbage
        "ai_confidence": 0.65,
        "ai_model": "CivicFix-HybridCV-EdgeColor",
        "ai_suggestion_accepted": False,
        "allow_duplicate_submission": True
    }

    create_res = client.post("/api/complaints", headers=headers, json=complaint_payload)
    assert create_res.status_code == 201
    created = create_res.json()

    # The citizen's final selected category MUST remain authoritative
    assert created["category"] == "streetlight"
    assert created["ai_category"] == "garbage"
    assert created["ai_suggestion_accepted"] is False
    assert created["ai_confidence"] == 0.65


# ==================== TEST 10: DIRECT ROUTE ALIAS /ai/classify-image ====================
def test_classify_image_direct_url_alias(client, citizen_token):
    """Route without /api prefix (/ai/classify-image) also resolves correctly."""
    headers = {"Authorization": f"Bearer {citizen_token}"}
    img_data = create_image_bytes(draw_pattern="water_leak")
    files = {"file": ("water.jpg", img_data, "image/jpeg")}

    res = client.post("/ai/classify-image", headers=headers, files=files)
    assert res.status_code == 200
    assert "predicted_category" in res.json()

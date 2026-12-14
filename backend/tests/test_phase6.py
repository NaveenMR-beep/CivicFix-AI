import io
import uuid
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

def create_valid_image_bytes(format="JPEG", size=(120, 120), color=(0, 200, 100)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=color)
    img.save(buf, format=format)
    return buf.getvalue()

@pytest.fixture(scope="module")
def citizen_a_token(client):
    email = f"p6_citizen_a_{uuid.uuid4().hex[:6]}@example.com"
    res = client.post("/api/auth/register", json={
        "full_name": "Phase 6 Citizen A",
        "email": email,
        "password": "Password123!",
        "confirm_password": "Password123!"
    })
    assert res.status_code == 201
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def citizen_b_token(client):
    email = f"p6_citizen_b_{uuid.uuid4().hex[:6]}@example.com"
    res = client.post("/api/auth/register", json={
        "full_name": "Phase 6 Citizen B",
        "email": email,
        "password": "Password123!",
        "confirm_password": "Password123!"
    })
    assert res.status_code == 201
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def staff_token(client):
    res = client.post("/api/auth/login", json={
        "email": "staff.roads@civicfix.gov",
        "password": "Staff123!"
    })
    assert res.status_code == 200
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def admin_token(client):
    res = client.post("/api/auth/login", json={
        "email": "admin@civicfix.gov",
        "password": "Admin123!"
    })
    assert res.status_code == 200
    return res.json()["access_token"]


# ==================== TEST 1: REPAIR EVIDENCE UPLOAD & RBAC ====================
def test_repair_evidence_upload_permissions(client, citizen_a_token, staff_token):
    # Citizen creates a complaint
    comp_res = client.post(
        "/api/complaints",
        json={
            "category": "pothole",
            "title": f"Test Pothole for Evidence {uuid.uuid4().hex[:4]}",
            "description": "Road damage requiring repair evidence",
            "latitude": 13.5511,
            "longitude": 77.1122,
            "address": "Ring Road Sector 9"
        },
        headers={"Authorization": f"Bearer {citizen_a_token}"}
    )
    assert comp_res.status_code == 201
    complaint_id = comp_res.json()["id"]

    # 1. Citizen cannot upload repair evidence (403 Forbidden)
    img_data = create_valid_image_bytes()
    bad_upload = client.post(
        f"/api/staff/complaints/{complaint_id}/repair-evidence",
        files={"file": ("repair.jpg", img_data, "image/jpeg")},
        data={"notes": "Illegal attempt"},
        headers={"Authorization": f"Bearer {citizen_a_token}"}
    )
    assert bad_upload.status_code == 403

    # 2. Staff can upload repair evidence successfully
    staff_upload = client.post(
        f"/api/staff/complaints/{complaint_id}/repair-evidence",
        files={"file": ("repair.jpg", img_data, "image/jpeg")},
        data={"notes": "Pothole filled with cold mix asphalt and compacted", "mark_as_resolved": "true"},
        headers={"Authorization": f"Bearer {staff_token}"}
    )
    assert staff_upload.status_code == 200
    data = staff_upload.json()
    assert len(data["repair_evidence"]) >= 1
    assert data["status"] == "resolved"


# ==================== TEST 2: REPAIR EVIDENCE FILE VALIDATION ====================
def test_repair_evidence_validation_rejects_empty_and_corrupt(client, staff_token):
    # Create complaint as staff/admin directly
    comp_res = client.post(
        "/api/complaints",
        json={
            "category": "roads",
            "title": f"Validation test {uuid.uuid4().hex[:4]}",
            "description": "Validation check",
            "latitude": 13.9100,
            "longitude": 77.4200,
            "address": "Validation Ave",
            "allow_duplicate_submission": True
        },
        headers={"Authorization": f"Bearer {staff_token}"}
    )
    assert comp_res.status_code == 201
    complaint_id = comp_res.json()["id"]

    # Empty file
    empty_res = client.post(
        f"/api/staff/complaints/{complaint_id}/repair-evidence",
        files={"file": ("empty.jpg", b"", "image/jpeg")},
        headers={"Authorization": f"Bearer {staff_token}"}
    )
    assert empty_res.status_code == 400

    # Corrupt fake image
    corrupt_res = client.post(
        f"/api/staff/complaints/{complaint_id}/repair-evidence",
        files={"file": ("corrupt.jpg", b"NOT_A_REAL_IMAGE_DATA", "image/jpeg")},
        headers={"Authorization": f"Bearer {staff_token}"}
    )
    assert corrupt_res.status_code == 400


# ==================== TEST 3: NOTIFICATION CREATION & USER ISOLATION ====================
def test_notifications_creation_and_isolation(client, citizen_a_token, citizen_b_token, staff_token):
    import random
    rand_offset = random.uniform(0.01, 0.99)
    # Citizen A creates complaint (pothole -> auto-assigned to ROADS department)
    comp_res = client.post(
        "/api/complaints",
        json={
            "category": "pothole",
            "title": f"Pothole issue {uuid.uuid4().hex[:4]}",
            "description": "Needs road repair",
            "latitude": round(18.0 + rand_offset, 4),
            "longitude": round(76.0 + rand_offset, 4),
            "address": "Central Market North Sector",
            "allow_duplicate_submission": True
        },
        headers={"Authorization": f"Bearer {citizen_a_token}"}
    )
    assert comp_res.status_code == 201
    complaint_id = comp_res.json()["id"]

    # Staff updates status to in_progress -> generates notification for Citizen A
    status_res = client.patch(
        f"/api/staff/complaints/{complaint_id}/status",
        json={"status": "in_progress", "notes": "Crews dispatched to location"},
        headers={"Authorization": f"Bearer {staff_token}"}
    )
    assert status_res.status_code == 200

    # Citizen A checks notifications summary
    notif_res = client.get("/api/notifications/summary", headers={"Authorization": f"Bearer {citizen_a_token}"})
    assert notif_res.status_code == 200
    summary = notif_res.json()
    assert summary["unread_count"] >= 1
    assert any(n["complaint_id"] == complaint_id for n in summary["notifications"])
    target_notif = next(n for n in summary["notifications"] if n["complaint_id"] == complaint_id)

    # Citizen B cannot mark Citizen A's notification as read (403 Forbidden)
    forbidden_mark = client.patch(
        f"/api/notifications/{target_notif['id']}/read",
        headers={"Authorization": f"Bearer {citizen_b_token}"}
    )
    assert forbidden_mark.status_code == 403

    # Citizen A marks their notification as read
    good_mark = client.patch(
        f"/api/notifications/{target_notif['id']}/read",
        headers={"Authorization": f"Bearer {citizen_a_token}"}
    )
    assert good_mark.status_code == 200
    assert good_mark.json()["is_read"] is True


# ==================== TEST 4: RECURRING ISSUES ANALYTICS ENDPOINT ====================
def test_recurring_issues_analytics(client, staff_token):
    res = client.get("/api/analytics/recurring-issues", headers={"Authorization": f"Bearer {staff_token}"})
    assert res.status_code == 200
    data = res.json()
    assert "repeated_areas_count" in data
    assert "reopened_complaints_count" in data
    assert "high_priority_unresolved" in data
    assert "average_resolution_hours_by_category" in data

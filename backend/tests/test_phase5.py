import uuid
import random
import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

@pytest.fixture(scope="module")
def citizen_a_token(client):
    email = f"citizen_a_{uuid.uuid4().hex[:6]}@example.com"
    res = client.post("/api/auth/register", json={
        "full_name": "Citizen A",
        "email": email,
        "password": "Password123!",
        "confirm_password": "Password123!"
    })
    assert res.status_code == 201
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def citizen_b_token(client):
    email = f"citizen_b_{uuid.uuid4().hex[:6]}@example.com"
    res = client.post("/api/auth/register", json={
        "full_name": "Citizen B",
        "email": email,
        "password": "Password123!",
        "confirm_password": "Password123!"
    })
    assert res.status_code == 201
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def admin_token(client):
    res = client.post("/api/auth/login", json={
        "email": "admin@civicfix.gov",
        "password": "Admin123!"
    })
    assert res.status_code == 200
    return res.json()["access_token"]

# ==================== TEST 1: PRIORITY CALCULATION ON COMPLAINT SUBMISSION ====================
def test_priority_calculation_on_submission(client, citizen_a_token):
    # Submitting pothole complaint at randomized unique location
    rand_offset = random.uniform(0.01, 0.99)
    res = client.post(
        "/api/complaints",
        json={
            "category": "pothole",
            "title": f"Severe road crater test {uuid.uuid4().hex[:4]}",
            "description": "Hazardous road crater causing traffic disturbance",
            "latitude": round(15.0 + rand_offset, 4),
            "longitude": round(75.0 + rand_offset, 4),
            "address": "State Highway Outer Sector"
        },
        headers={"Authorization": f"Bearer {citizen_a_token}"}
    )
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["severity_score"] >= 70
    assert data["safety_risk_score"] >= 75
    assert data["priority_score"] > 0
    assert data["priority_level"] in ["Critical", "High", "Medium", "Low"]
    assert "Priority" in data["priority_explanation"]

# ==================== TEST 2: DUPLICATE DETECTION ====================
def test_duplicate_detection_check_and_prevention(client, citizen_a_token, citizen_b_token):
    rand_offset = random.uniform(0.01, 0.99)
    lat = round(16.0 + rand_offset, 4)
    lon = round(76.0 + rand_offset, 4)
    
    # Citizen A files a complaint
    res1 = client.post(
        "/api/complaints",
        json={
            "category": "garbage",
            "title": f"Garbage accumulation {uuid.uuid4().hex[:4]}",
            "description": "Overflowing bin on street corner",
            "latitude": lat,
            "longitude": lon,
            "address": "District Market Center"
        },
        headers={"Authorization": f"Bearer {citizen_a_token}"}
    )
    assert res1.status_code == 201
    complaint_1 = res1.json()

    # Query duplicate check endpoint directly
    check_res = client.post(
        f"/api/complaints/check-duplicates?latitude={lat}&longitude={lon}&category=garbage&description=Overflowing%20bin"
    )
    assert check_res.status_code == 200
    check_data = check_res.json()
    assert check_data["is_duplicate_suspected"] is True
    assert len(check_data["duplicates"]) > 0
    assert check_data["duplicates"][0]["tracking_number"] == complaint_1["tracking_number"]

    # Citizen B tries to report the exact same issue at the same coordinates without allow_duplicate_submission
    res2 = client.post(
        "/api/complaints",
        json={
            "category": "garbage",
            "title": "Trash pile at market corner",
            "description": "Overflowing bin on street corner",
            "latitude": lat + 0.0001,
            "longitude": lon + 0.0001,
            "address": "District Market Center",
            "allow_duplicate_submission": False
        },
        headers={"Authorization": f"Bearer {citizen_b_token}"}
    )
    assert res2.status_code == 409
    conflict_data = res2.json()["detail"]
    assert "existing_complaint" in conflict_data

    # Citizen B chooses to proceed anyway with allow_duplicate_submission=True
    res3 = client.post(
        "/api/complaints",
        json={
            "category": "garbage",
            "title": "Trash pile at market corner",
            "description": "Overflowing bin on street corner",
            "latitude": lat + 0.0001,
            "longitude": lon + 0.0001,
            "address": "District Market Center",
            "allow_duplicate_submission": True
        },
        headers={"Authorization": f"Bearer {citizen_b_token}"}
    )
    assert res3.status_code == 201

# ==================== TEST 3: COMMUNITY CONFIRMATION & PRIORITY BOOST ====================
def test_community_confirmation_increases_impact_and_priority(client, citizen_a_token, citizen_b_token):
    rand_offset = random.uniform(0.01, 0.99)
    # Citizen A creates complaint
    res1 = client.post(
        "/api/complaints",
        json={
            "category": "water_leak",
            "title": f"Broken main water valve {uuid.uuid4().hex[:4]}",
            "description": "Water overflowing onto roadway",
            "latitude": round(17.0 + rand_offset, 4),
            "longitude": round(77.0 + rand_offset, 4),
            "address": "Sector Water Works"
        },
        headers={"Authorization": f"Bearer {citizen_a_token}"}
    )
    assert res1.status_code == 201
    comp = res1.json()
    initial_impact = comp["community_impact_score"]
    initial_priority = comp["priority_score"]

    # Citizen B confirms this complaint
    confirm_res = client.post(
        f"/api/complaints/{comp['id']}/confirm",
        json={
            "confirmation_type": "impacts_me",
            "comment": "Affects our whole residential block as well"
        },
        headers={"Authorization": f"Bearer {citizen_b_token}"}
    )
    assert confirm_res.status_code == 200
    updated_comp = confirm_res.json()
    assert updated_comp["community_impact_score"] > initial_impact
    assert updated_comp["confirmations_count"] == 1
    assert updated_comp["has_confirmed"] is True

    # Citizen B cannot confirm again (duplicate confirmation prevented)
    dup_confirm_res = client.post(
        f"/api/complaints/{comp['id']}/confirm",
        json={"confirmation_type": "impacts_me"},
        headers={"Authorization": f"Bearer {citizen_b_token}"}
    )
    assert dup_confirm_res.status_code == 400

# ==================== TEST 4: ADMIN PRIORITY CONFIG CALIBRATION ====================
def test_admin_priority_config_flow(client, admin_token):
    # Get current config
    get_res = client.get("/api/admin/priority-config", headers={"Authorization": f"Bearer {admin_token}"})
    assert get_res.status_code == 200
    curr_cfg = get_res.json()
    assert "severity_weight" in curr_cfg

    # Invalid weights (do not sum to 1.0)
    bad_res = client.put(
        "/api/admin/priority-config",
        json={
            "severity_weight": 0.5,
            "safety_risk_weight": 0.5,
            "community_impact_weight": 0.5
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert bad_res.status_code == 400

    # Valid weights (sum to 1.0)
    good_res = client.put(
        "/api/admin/priority-config",
        json={
            "severity_weight": 0.35,
            "safety_risk_weight": 0.35,
            "community_impact_weight": 0.30
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert good_res.status_code == 200
    data = good_res.json()
    assert data["severity_weight"] == 0.35
    assert data["community_impact_weight"] == 0.30

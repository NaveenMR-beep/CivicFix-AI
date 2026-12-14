import asyncio
import io
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient
from PIL import Image

from app.config import get_allowed_origins, settings
from app.routers import complaints
from app.services import image_storage as image_storage_module
from app.services.image_storage import (
    ImageStorageConfigurationError,
    image_storage,
)


def image_bytes(image_format: str = "JPEG") -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (32, 32), (20, 140, 80)).save(buffer, format=image_format)
    return buffer.getvalue()


@pytest.fixture
def photo_client(tmp_path, monkeypatch):
    monkeypatch.setattr(image_storage_module, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(complaints, "UPLOAD_DIR", tmp_path)
    monkeypatch.delenv("RENDER", raising=False)

    app = FastAPI()
    app.include_router(complaints.router, prefix="/api")
    with TestClient(app) as client:
        yield client


@pytest.mark.parametrize(
    ("image_format", "filename", "content_type"),
    [
        ("JPEG", "report.jpg", "image/jpeg"),
        ("JPEG", "report.jpeg", "image/jpeg"),
        ("PNG", "report.png", "image/png"),
        ("WEBP", "report.webp", "image/webp"),
    ],
)
def test_upload_returns_retrievable_image(
    photo_client, image_format, filename, content_type
):
    response = photo_client.post(
        "/api/complaints/upload-image",
        files={"file": (filename, image_bytes(image_format), content_type)},
    )

    assert response.status_code == 200
    image_url = response.json()["image_url"]
    assert image_url.startswith("/api/complaints/images/")

    image_response = photo_client.get(image_url)
    assert image_response.status_code == 200
    assert image_response.headers["content-type"] == content_type


def test_legacy_bare_filename_is_read_for_image_verification(photo_client):
    original = image_bytes()
    response = photo_client.post(
        "/api/complaints/upload-image",
        files={"file": ("report.jpg", original, "image/jpeg")},
    )
    filename = response.json()["image_url"].rsplit("/", 1)[-1]

    retrieved = asyncio.run(image_storage.read_for_verification(filename))

    assert retrieved == original


def test_upload_rejects_unsupported_and_mismatched_images(photo_client):
    unsupported = photo_client.post(
        "/api/complaints/upload-image",
        files={"file": ("file.gif", image_bytes(), "image/gif")},
    )
    mismatched = photo_client.post(
        "/api/complaints/upload-image",
        files={"file": ("file.jpg", image_bytes("PNG"), "image/jpeg")},
    )

    assert unsupported.status_code == 400
    assert "Unsupported" in unsupported.json()["detail"]
    assert mismatched.status_code == 400
    assert "contents do not match" in mismatched.json()["detail"]


def test_upload_rejects_images_over_five_megabytes(photo_client):
    response = photo_client.post(
        "/api/complaints/upload-image",
        files={"file": ("large.jpg", b"x" * (5 * 1024 * 1024 + 1), "image/jpeg")},
    )

    assert response.status_code == 400
    assert "exceeds maximum upload size of 5 MB" in response.json()["detail"]


def test_cors_origins_include_production_and_local_without_wildcard():
    config = SimpleNamespace(CORS_ORIGINS="", ALLOWED_ORIGINS="")

    origins = get_allowed_origins(config)

    assert "https://civicfix-ai-frontend-five.vercel.app" in origins
    assert "http://localhost:5173" in origins
    assert "http://localhost:3000" in origins
    assert "*" not in origins


def test_cors_rejects_wildcard_when_credentials_are_enabled():
    config = SimpleNamespace(CORS_ORIGINS="*", ALLOWED_ORIGINS="")

    with pytest.raises(ValueError, match="explicit"):
        get_allowed_origins(config)


def test_cors_preflight_allows_deployed_frontend():
    app = FastAPI()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_allowed_origins(
            SimpleNamespace(CORS_ORIGINS="", ALLOWED_ORIGINS="")
        ),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.post("/upload")
    def upload():
        return {"ok": True}

    response = TestClient(app).options(
        "/upload",
        headers={
            "Origin": "https://civicfix-ai-frontend-five.vercel.app",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization",
        },
    )

    assert response.status_code == 200
    assert (
        response.headers["access-control-allow-origin"]
        == "https://civicfix-ai-frontend-five.vercel.app"
    )

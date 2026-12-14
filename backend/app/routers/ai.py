import os
import tempfile
import uuid
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, status
from app.config import settings
from app.services.image_classifier import image_classifier_service
from app.ai.classifier import classifier
from app.schemas import AIClassificationResponse, AIAnalysisResponse
from app.models import User
from app.auth import get_current_user, get_current_user_optional
from app.services.image_storage import (
    ImageStorageConfigurationError,
    ImageStorageError,
    image_storage,
)
from app.services.image_validation import (
    MAX_IMAGE_UPLOAD_BYTES,
    InvalidImageUpload,
    validate_image_upload,
)

router = APIRouter(prefix="/ai", tags=["AI Computer Vision"])


@router.post("/classify-image", response_model=AIClassificationResponse)
async def classify_image_endpoint(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    Production-grade AI image classification endpoint for civic complaint photographs.
    - Requires authenticated citizen, staff, or admin user.
    - Validates image file extension, size limit, and file integrity.
    - Safely pre-processes the image without exposing internal server paths.
    - Runs the computer vision classifier and returns category, confidence, features,
      quality analysis, model version, and transparent limitations.
    """
    try:
        contents = await file.read(MAX_IMAGE_UPLOAD_BYTES + 1)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to read uploaded image data."
        )

    try:
        safe_ext, media_type = validate_image_upload(file.filename, contents)
    except InvalidImageUpload as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    # Execute classification via service
    try:
        result = image_classifier_service.classify(contents, filename=file.filename or "")
    except ValueError as ve:
        # Client-side input validation error (corrupted, unreadable, or wrong format)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve)
        )
    except Exception:
        # Unhandled server exception: do NOT leak filesystem path or stack trace
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Computer vision classification failed due to an internal processing error. Please try again."
        )

    safe_filename = f"classified_{uuid.uuid4().hex}{safe_ext}"
    try:
        result["image_url"] = await image_storage.store(
            contents,
            safe_filename,
            media_type,
        )
    except ImageStorageConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ImageStorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return result


@router.post("/analyze-image", response_model=AIAnalysisResponse)
async def analyze_image_endpoint(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user_optional)
):
    """
    Backwards-compatible image analysis endpoint.
    """
    contents = await file.read(MAX_IMAGE_UPLOAD_BYTES + 1)
    try:
        safe_ext, media_type = validate_image_upload(file.filename, contents)
    except InvalidImageUpload as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    file_descriptor, temporary_path = tempfile.mkstemp(suffix=safe_ext)
    os.close(file_descriptor)
    try:
        Path(temporary_path).write_bytes(contents)
        analysis = classifier.classify_image(temporary_path)
    finally:
        Path(temporary_path).unlink(missing_ok=True)

    safe_filename = f"report_{uuid.uuid4().hex}{safe_ext}"
    try:
        analysis["image_url"] = await image_storage.store(
            contents,
            safe_filename,
            media_type,
        )
    except ImageStorageConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ImageStorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    return analysis

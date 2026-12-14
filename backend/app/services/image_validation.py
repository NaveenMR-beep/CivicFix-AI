import io
import warnings
from pathlib import Path

from PIL import Image, UnidentifiedImageError


MAX_IMAGE_UPLOAD_BYTES = 5 * 1024 * 1024
_IMAGE_FORMATS = {
    ".jpg": ("JPEG", "image/jpeg"),
    ".jpeg": ("JPEG", "image/jpeg"),
    ".png": ("PNG", "image/png"),
    ".webp": ("WEBP", "image/webp"),
}
_MAX_IMAGE_PIXELS = 40_000_000


class InvalidImageUpload(ValueError):
    pass


def validate_image_upload(
    filename: str | None,
    contents: bytes,
    max_bytes: int = MAX_IMAGE_UPLOAD_BYTES,
) -> tuple[str, str]:
    extension = Path(filename or "").suffix.lower()
    if extension not in _IMAGE_FORMATS:
        raise InvalidImageUpload(
            "Unsupported image format. Allowed formats: JPG, JPEG, PNG, and WebP."
        )
    if not contents:
        raise InvalidImageUpload("Uploaded image file is empty.")
    if len(contents) > max_bytes:
        raise InvalidImageUpload(
            f"Image exceeds maximum upload size of {max_bytes // (1024 * 1024)} MB."
        )

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(contents)) as image:
                actual_format = image.format
                width, height = image.size
                if width * height > _MAX_IMAGE_PIXELS:
                    raise InvalidImageUpload("Image dimensions are too large to process safely.")
                image.verify()
    except InvalidImageUpload:
        raise
    except (
        UnidentifiedImageError,
        OSError,
        SyntaxError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as exc:
        raise InvalidImageUpload(
            "Uploaded file is not a valid or readable image."
        ) from exc

    expected_format, media_type = _IMAGE_FORMATS[extension]
    if actual_format != expected_format:
        raise InvalidImageUpload(
            f"The image contents do not match the .{extension[1:]} file extension."
        )

    safe_extension = ".jpg" if actual_format == "JPEG" else extension
    return safe_extension, media_type

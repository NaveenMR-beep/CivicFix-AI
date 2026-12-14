import asyncio
import logging
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from sqlalchemy.exc import SQLAlchemyError

from app.config import UPLOAD_DIR
from app.database import SessionLocal
from app.models import StoredImage

logger = logging.getLogger(__name__)

_SAFE_FILENAME = re.compile(r"^[A-Za-z0-9_-]+\.(?:jpg|jpeg|png|webp)$", re.IGNORECASE)


class ImageStorageConfigurationError(RuntimeError):
    pass


class ImageStorageError(RuntimeError):
    pass


class ImageStorage:
    @property
    def provider(self) -> str:
        return "database"

    def _validate_filename(self, filename: str) -> None:
        if not _SAFE_FILENAME.fullmatch(filename):
            raise ImageStorageError("Invalid generated image filename.")

    @staticmethod
    def _save_to_db(filename: str, media_type: str, contents: bytes) -> None:
        db = SessionLocal()
        try:
            record = StoredImage(
                filename=filename,
                content_type=media_type,
                data=contents,
            )
            db.add(record)
            db.commit()
        except SQLAlchemyError as exc:
            db.rollback()
            raise exc
        finally:
            db.close()

    @staticmethod
    def _read_from_db(filename: str) -> tuple[bytes, str] | None:
        db = SessionLocal()
        try:
            record = db.query(StoredImage).filter(StoredImage.filename == filename).first()
            if record is None:
                return None
            return bytes(record.data), record.content_type
        finally:
            db.close()

    async def store(
        self,
        contents: bytes,
        filename: str,
        media_type: str,
        local_url_prefix: str = "/api/complaints/images",
    ) -> str:
        self._validate_filename(filename)
        try:
            await asyncio.to_thread(self._save_to_db, filename, media_type, contents)
        except SQLAlchemyError as exc:
            logger.exception("Could not save uploaded image to database.")
            raise ImageStorageError("The server could not save the image.") from exc
        return f"{local_url_prefix.rstrip('/')}/{filename}"

    async def read_with_type(self, filename: str) -> tuple[bytes, str] | None:
        if not _SAFE_FILENAME.fullmatch(filename):
            return None
        try:
            result = await asyncio.to_thread(self._read_from_db, filename)
            if result is not None:
                return result
        except SQLAlchemyError:
            logger.warning("Could not read image %s from database.", filename)

        local_path = (UPLOAD_DIR / filename).resolve()
        if local_path.parent == UPLOAD_DIR.resolve() and local_path.is_file():
            try:
                contents = await asyncio.to_thread(local_path.read_bytes)
                ext = local_path.suffix.lower()
                media_type = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
                return contents, media_type
            except OSError:
                return None
        return None

    async def read_for_verification(self, image_url: str) -> bytes | None:
        parsed = urlsplit(image_url)
        path = unquote(parsed.path)
        filename = Path(path).name
        if not _SAFE_FILENAME.fullmatch(filename):
            return None
        result = await self.read_with_type(filename)
        return result[0] if result is not None else None


image_storage = ImageStorage()

import logging
import mimetypes
import uuid
from pathlib import Path

import aiofiles

from app.config import settings

logger = logging.getLogger(__name__)


def new_file_id() -> str:
    return str(uuid.uuid4())


def _detect_content_type(filename: str) -> str:
    mime, _ = mimetypes.guess_type(filename)
    return mime or "application/octet-stream"


async def save_upload(
    filename: str,
    data: bytes,
    subfolder: str = "",
) -> tuple[str, str]:
    """
    File save karo — S3 ya local disk.
    Returns: (file_id, storage_path)
    """
    file_id = new_file_id()
    suffix = Path(filename).suffix
    stored_name = f"{file_id}{suffix}"

    if settings.s3_enabled:
        from app.services.s3_service import upload_to_s3
        s3_key = f"{subfolder}/{stored_name}" if subfolder else stored_name
        await upload_to_s3(
            file_bytes=data,
            s3_key=s3_key,
            content_type=_detect_content_type(filename),
        )
        logger.info(f"Saved to S3: {s3_key}")
        return file_id, s3_key

    dest_dir = settings.upload_path / subfolder if subfolder else settings.upload_path
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / stored_name

    async with aiofiles.open(dest_path, "wb") as f:
        await f.write(data)

    logger.info(f"Saved locally: {dest_path}")
    return file_id, str(dest_path)


def get_file_url(storage_path: str, expires_in: int = 3600) -> str:
    """
    File ka URL generate karo.
    S3 → presigned URL (temporary, secure)
    Local → file path (dev only)
    """
    if settings.s3_enabled:
        from app.services.s3_service import generate_presigned_url
        return generate_presigned_url(storage_path, expires_in)
    return f"file://{storage_path}"


def get_upload_path(file_id: str, subfolder: str = "") -> Path | None:
    """Local disk pe file dhundho (backward compatibility)."""
    search_dir = settings.upload_path / subfolder if subfolder else settings.upload_path
    matches = list(search_dir.glob(f"{file_id}*"))
    return matches[0] if matches else None
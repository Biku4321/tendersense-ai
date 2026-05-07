"""
Storage Service
---------------
Handles saving uploaded files to disk and retrieving them.
In production this would be replaced with S3 or GCS.
"""

import uuid
from pathlib import Path

import aiofiles

from app.config import settings


def new_file_id() -> str:
    return str(uuid.uuid4())


async def save_upload(filename: str, data: bytes, subfolder: str = "") -> tuple[str, Path]:
    """
    Save raw bytes to the upload directory.
    Returns (file_id, full_path).
    """
    file_id = new_file_id()
    dest_dir = settings.upload_path / subfolder if subfolder else settings.upload_path
    dest_dir.mkdir(parents=True, exist_ok=True)

    suffix = Path(filename).suffix
    dest_path = dest_dir / f"{file_id}{suffix}"

    async with aiofiles.open(dest_path, "wb") as f:
        await f.write(data)

    return file_id, dest_path


def get_upload_path(file_id: str, subfolder: str = "") -> Path | None:
    """Find a file by its ID prefix in the upload directory."""
    search_dir = settings.upload_path / subfolder if subfolder else settings.upload_path
    matches = list(search_dir.glob(f"{file_id}*"))
    return matches[0] if matches else None

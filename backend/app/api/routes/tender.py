import logging
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_role
from app.config import settings
from app.core.criteria_extractor import build_tender_document
from app.core.document_parser import parse_document_bytes
from app.db.database import get_db
from app.db.models import UserModel
from app.db.repositories import TenderRepository
from app.models.tender import TenderDocument
from app.services.storage_service import save_upload

router = APIRouter(prefix="/tender", tags=["tender"])
logger = logging.getLogger(__name__)


@router.post("/upload", response_model=TenderDocument)
async def upload_tender(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(require_role("admin", "evaluator")),
):
    if not file.filename:
        raise HTTPException(400, "No filename provided")

    data = await file.read()
    if len(data) > settings.max_file_size_bytes:
        raise HTTPException(413, f"File exceeds {settings.max_file_size_mb}MB")

    file_id, file_path = await save_upload(file.filename, data, subfolder="tenders")
    logger.info(f"[{current_user.email}] Tender uploaded: {file.filename}")

    try:
        parsed = parse_document_bytes(data, file.filename)
    except ValueError as e:
        raise HTTPException(422, str(e))

    if not parsed.text.strip():
        raise HTTPException(422, "Could not extract any text from the document.")

    try:
        tender = build_tender_document(file_id, file.filename, parsed.text)
    except Exception as e:
        logger.error(f"Criteria extraction failed: {e}")
        raise HTTPException(500, f"Criteria extraction failed: {str(e)}")

    saved = await TenderRepository.create(db, tender)
    logger.info(f"Tender {saved.id} saved — {len(saved.criteria)} criteria by {current_user.email}")
    return saved


@router.get("/", response_model=list[TenderDocument])
async def list_tenders(
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(get_current_user),
):
    return await TenderRepository.get_all(db)


@router.get("/{tender_id}", response_model=TenderDocument)
async def get_tender(
    tender_id: str,
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(get_current_user),
):
    tender = await TenderRepository.get_by_id(db, tender_id)
    if not tender:
        raise HTTPException(404, f"Tender '{tender_id}' not found")
    return tender
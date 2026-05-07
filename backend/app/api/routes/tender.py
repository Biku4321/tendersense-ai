"""
Tender Routes
-------------
POST /tender/upload  — upload a tender document, extract criteria, return TenderDocument
GET  /tender/{id}    — retrieve a previously uploaded tender
"""

import uuid
import logging
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import settings
from app.core.criteria_extractor import build_tender_document
from app.core.document_parser import parse_document_bytes
from app.models.tender import TenderDocument
from app.services.storage_service import save_upload

router = APIRouter(prefix="/tender", tags=["tender"])
logger = logging.getLogger(__name__)

# In-memory store (replace with DB in production)
_tender_store: dict[str, TenderDocument] = {}


@router.post("/upload", response_model=TenderDocument)
async def upload_tender(file: UploadFile = File(...)):
    """
    Upload a tender document (PDF, DOCX, or image).
    Extracts text via OCR/parser, then uses LLM to extract eligibility criteria.
    Returns the full TenderDocument with structured criteria list.
    """
    if not file.filename:
        raise HTTPException(400, "No filename provided")

    data = await file.read()

    if len(data) > settings.max_file_size_bytes:
        raise HTTPException(413, f"File exceeds maximum size of {settings.max_file_size_mb}MB")

    # Save to disk
    file_id, file_path = await save_upload(file.filename, data, subfolder="tenders")
    logger.info(f"Tender uploaded: {file.filename} → {file_path}")

    # Parse document text
    try:
        parsed = parse_document_bytes(data, file.filename)
    except ValueError as e:
        raise HTTPException(422, str(e))

    if not parsed.text.strip():
        raise HTTPException(422, "Could not extract any text from the document. Check file quality.")

    # Extract criteria via LLM
    try:
        tender = build_tender_document(file_id, file.filename, parsed.text)
    except Exception as e:
        logger.error(f"Criteria extraction failed: {e}")
        raise HTTPException(500, f"Criteria extraction failed: {str(e)}")

    _tender_store[tender.id] = tender
    logger.info(f"Tender {tender.id}: extracted {len(tender.criteria)} criteria")
    return tender


@router.get("/{tender_id}", response_model=TenderDocument)
def get_tender(tender_id: str):
    """Retrieve a previously processed tender document."""
    tender = _tender_store.get(tender_id)
    if not tender:
        raise HTTPException(404, f"Tender '{tender_id}' not found")
    return tender


@router.get("/", response_model=list[TenderDocument])
def list_tenders():
    """List all uploaded tenders (summary)."""
    return list(_tender_store.values())

import logging
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_role
from app.core.bid_parser import extract_bid_values
from app.core.document_parser import parse_document_bytes
from app.db.database import get_db
from app.db.models import UserModel
from app.db.repositories import BidderRepository, TenderRepository
from app.models.bidder import BidDocument, Bidder, DocumentType
from app.services.storage_service import save_upload

router = APIRouter(prefix="/bidder", tags=["bidder"])
logger = logging.getLogger(__name__)


@router.post("/upload", response_model=Bidder)
async def upload_bidder(
    bidder_name: str = Form(...),
    tender_id: str = Form(...),
    files: list[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(require_role("admin", "evaluator")),
):
    tender = await TenderRepository.get_by_id(db, tender_id)
    if not tender:
        raise HTTPException(404, f"Tender '{tender_id}' not found.")

    bidder_id = str(uuid.uuid4())[:8]
    documents: list[BidDocument] = []

    for upload in files:
        if not upload.filename:
            continue
        data = await upload.read()
        await save_upload(upload.filename, data, subfolder=f"bids/{bidder_id}")

        try:
            parsed = parse_document_bytes(data, upload.filename)
        except ValueError as e:
            logger.warning(f"Skipping {upload.filename}: {e}")
            continue

        documents.append(BidDocument(
            filename=upload.filename,
            doc_type=DocumentType(parsed.doc_type),
            raw_text=parsed.text,
            ocr_used=parsed.ocr_used,
            ocr_confidence=parsed.ocr_confidence,
        ))

    if not documents:
        raise HTTPException(422, "No valid documents could be parsed.")

    bidder = Bidder(id=bidder_id, name=bidder_name, documents=documents)
    saved = await BidderRepository.create(db, bidder, tender_id=tender_id)
    logger.info(f"[{current_user.email}] Bidder '{bidder_name}' registered")
    return saved


@router.post("/{bidder_id}/parse", response_model=Bidder)
async def parse_bidder(
    bidder_id: str,
    tender_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(require_role("admin", "evaluator")),
):
    bidder = await BidderRepository.get_by_id(db, bidder_id)
    if not bidder:
        raise HTTPException(404, f"Bidder '{bidder_id}' not found")

    tender = await TenderRepository.get_by_id(db, tender_id)
    if not tender:
        raise HTTPException(404, f"Tender '{tender_id}' not found")

    try:
        extracted = extract_bid_values(bidder, tender.criteria)
    except Exception as e:
        raise HTTPException(500, f"Bid parsing failed: {e}")

    updated = await BidderRepository.update_extracted_values(db, bidder_id, extracted)
    logger.info(f"[{current_user.email}] Parsed bidder {bidder_id}")
    return updated


@router.get("/{bidder_id}", response_model=Bidder)
async def get_bidder(
    bidder_id: str,
    db: AsyncSession = Depends(get_db),
    _: UserModel = Depends(get_current_user),
):
    bidder = await BidderRepository.get_by_id(db, bidder_id)
    if not bidder:
        raise HTTPException(404, f"Bidder '{bidder_id}' not found")
    return bidder
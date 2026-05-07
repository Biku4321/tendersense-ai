"""
Bidder Routes
-------------
POST /bidder/upload          — upload one or more bid documents for a bidder
POST /bidder/{id}/parse      — parse a bidder's documents against tender criteria
GET  /bidder/{id}            — retrieve a bidder record
"""

import logging
import uuid
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.core.bid_parser import extract_bid_values
from app.core.document_parser import parse_document_bytes
from app.models.bidder import BidDocument, Bidder, DocumentType
from app.models.tender import TenderDocument
from app.services.storage_service import save_upload

router = APIRouter(prefix="/bidder", tags=["bidder"])
logger = logging.getLogger(__name__)

# In-memory stores (replace with DB in production)
_bidder_store: dict[str, Bidder] = {}
_tender_ref: dict[str, TenderDocument] = {}   # Injected by evaluation route


def _register_tender(tender: TenderDocument):
    """Called by evaluation route to make tender accessible here."""
    _tender_ref[tender.id] = tender


@router.post("/upload", response_model=Bidder)
async def upload_bidder(
    bidder_name: str = Form(...),
    tender_id: str = Form(...),
    files: list[UploadFile] = File(...),
):
    """
    Upload one or more documents for a single bidder.
    Parses each document and stores extracted text.
    Does NOT run evaluation yet — call /evaluate after all bidders are uploaded.
    """
    bidder_id = str(uuid.uuid4())[:8]
    documents: list[BidDocument] = []

    for upload in files:
        if not upload.filename:
            continue
        data = await upload.read()

        # Save to disk
        await save_upload(upload.filename, data, subfolder=f"bids/{bidder_id}")

        # Parse document
        try:
            parsed = parse_document_bytes(data, upload.filename)
        except ValueError as e:
            logger.warning(f"Skipping unsupported file {upload.filename}: {e}")
            continue

        doc = BidDocument(
            filename=upload.filename,
            doc_type=DocumentType(parsed.doc_type),
            raw_text=parsed.text,
            ocr_used=parsed.ocr_used,
            ocr_confidence=parsed.ocr_confidence,
        )
        documents.append(doc)
        logger.info(f"Parsed {upload.filename} ({parsed.doc_type}, OCR={parsed.ocr_used})")

    if not documents:
        raise HTTPException(422, "No valid documents could be parsed from the uploaded files.")

    bidder = Bidder(id=bidder_id, name=bidder_name, documents=documents)
    _bidder_store[bidder_id] = bidder

    logger.info(f"Bidder registered: {bidder_name} ({bidder_id}), {len(documents)} documents")
    return bidder


@router.post("/{bidder_id}/parse", response_model=Bidder)
def parse_bidder(bidder_id: str, tender_id: str):
    """
    Run LLM extraction on a bidder's documents against a specific tender's criteria.
    Populates bidder.extracted_values.
    """
    bidder = _bidder_store.get(bidder_id)
    if not bidder:
        raise HTTPException(404, f"Bidder '{bidder_id}' not found")

    tender = _tender_ref.get(tender_id)
    if not tender:
        raise HTTPException(404, f"Tender '{tender_id}' not found. Upload the tender first.")

    try:
        bidder.extracted_values = extract_bid_values(bidder, tender.criteria)
    except Exception as e:
        logger.error(f"Bid parsing failed for {bidder.name}: {e}")
        raise HTTPException(500, f"Bid parsing failed: {str(e)}")

    _bidder_store[bidder_id] = bidder
    return bidder


@router.get("/{bidder_id}", response_model=Bidder)
def get_bidder(bidder_id: str):
    bidder = _bidder_store.get(bidder_id)
    if not bidder:
        raise HTTPException(404, f"Bidder '{bidder_id}' not found")
    return bidder


@router.get("/", response_model=list[Bidder])
def list_bidders():
    return list(_bidder_store.values())

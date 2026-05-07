from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class DocumentType(str, Enum):
    PDF_TEXT = "pdf_text"
    PDF_SCANNED = "pdf_scanned"
    WORD = "word"
    IMAGE = "image"
    UNKNOWN = "unknown"


class ExtractedValue(BaseModel):
    criterion_id: str
    raw_text: str                       # The exact passage found in the document
    parsed_value: Optional[str] = None  # Normalised value, e.g. "5.2", "3", "true"
    source_document: str                # Filename of the document this came from
    page_number: Optional[int] = None
    ocr_confidence: Optional[float] = None  # 0–1, None if not OCR'd
    extraction_confidence: float = 1.0      # LLM confidence in the extraction


class BidDocument(BaseModel):
    filename: str
    doc_type: DocumentType = DocumentType.UNKNOWN
    raw_text: str = ""
    ocr_used: bool = False
    ocr_confidence: Optional[float] = None


class Bidder(BaseModel):
    id: str
    name: str
    documents: list[BidDocument] = Field(default_factory=list)
    extracted_values: list[ExtractedValue] = Field(default_factory=list)

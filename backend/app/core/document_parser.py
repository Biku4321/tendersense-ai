"""
Document Parser
---------------
Accepts PDF (text + scanned), DOCX, and image files.
Returns plain text + metadata about how it was extracted.
"""

import io
import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

SUPPORTED_IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".tiff", ".tif", ".bmp", ".webp"}
SUPPORTED_DOC_TYPES = {".pdf", ".docx", ".doc"} | SUPPORTED_IMAGE_TYPES


@dataclass
class ParsedDocument:
    text: str
    doc_type: str               # "pdf_text" | "pdf_scanned" | "word" | "image"
    ocr_used: bool
    ocr_confidence: float | None
    page_count: int | None


def _extract_pdf(file_bytes: bytes) -> ParsedDocument:
    """
    Extract text from PDF.
    - First attempt direct text extraction (PyMuPDF).
    - If little/no text found, treat pages as images and OCR them.
    """
    import fitz  # PyMuPDF
    from app.core.ocr_engine import ocr_image
    from PIL import Image

    doc = fitz.open(stream=file_bytes, filetype="pdf")
    pages_text = []
    ocr_confidences = []
    ocr_used = False

    for page in doc:
        text = page.get_text("text").strip()

        if len(text) > 50:
            # Enough real text — use it directly
            pages_text.append(text)
        else:
            # Scanned page — render to image then OCR
            ocr_used = True
            mat = fitz.Matrix(2.0, 2.0)  # 2x zoom for better OCR quality
            pix = page.get_pixmap(matrix=mat)
            img_bytes = pix.tobytes("png")

            from PIL import Image as PILImage
            image = PILImage.open(io.BytesIO(img_bytes))
            result = ocr_image(image, img_bytes)
            pages_text.append(result.text)
            ocr_confidences.append(result.confidence)

    full_text = "\n\n".join(pages_text)
    mean_conf = sum(ocr_confidences) / len(ocr_confidences) if ocr_confidences else None
    doc_type = "pdf_scanned" if ocr_used else "pdf_text"

    return ParsedDocument(
        text=full_text,
        doc_type=doc_type,
        ocr_used=ocr_used,
        ocr_confidence=mean_conf,
        page_count=len(doc),
    )


def _extract_word(file_bytes: bytes) -> ParsedDocument:
    """Extract text from .docx using python-docx."""
    from docx import Document

    doc = Document(io.BytesIO(file_bytes))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

    # Also pull text from tables
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                paragraphs.append(row_text)

    return ParsedDocument(
        text="\n".join(paragraphs),
        doc_type="word",
        ocr_used=False,
        ocr_confidence=None,
        page_count=None,
    )


def _extract_image(file_bytes: bytes, suffix: str) -> ParsedDocument:
    """OCR a standalone image file."""
    from PIL import Image as PILImage
    from app.core.ocr_engine import ocr_image

    image = PILImage.open(io.BytesIO(file_bytes))
    result = ocr_image(image, file_bytes)

    return ParsedDocument(
        text=result.text,
        doc_type="image",
        ocr_used=True,
        ocr_confidence=result.confidence,
        page_count=1,
    )


def parse_document(file_path: Path) -> ParsedDocument:
    """
    Main entry point.
    Dispatches to the right extractor based on file extension.
    """
    suffix = file_path.suffix.lower()
    file_bytes = file_path.read_bytes()

    if suffix == ".pdf":
        return _extract_pdf(file_bytes)
    elif suffix in (".docx", ".doc"):
        return _extract_word(file_bytes)
    elif suffix in SUPPORTED_IMAGE_TYPES:
        return _extract_image(file_bytes, suffix)
    else:
        logger.warning(f"Unsupported file type: {suffix}")
        raise ValueError(f"Unsupported file type: {suffix}. Supported: {SUPPORTED_DOC_TYPES}")


def parse_document_bytes(file_bytes: bytes, filename: str) -> ParsedDocument:
    """Parse from raw bytes (used by FastAPI file upload handler)."""
    suffix = Path(filename).suffix.lower()

    if suffix == ".pdf":
        return _extract_pdf(file_bytes)
    elif suffix in (".docx", ".doc"):
        return _extract_word(file_bytes)
    elif suffix in SUPPORTED_IMAGE_TYPES:
        return _extract_image(file_bytes, suffix)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

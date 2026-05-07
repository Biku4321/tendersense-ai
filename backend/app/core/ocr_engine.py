"""
OCR Engine
----------
Primary:  Tesseract (local, free)
Fallback: Google Document AI (cloud, requires credentials)

Falls back automatically when Tesseract confidence is below threshold.
"""

import io
import logging
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

logger = logging.getLogger(__name__)

OCR_CONFIDENCE_THRESHOLD = 0.60  # Below this → try cloud fallback


@dataclass
class OCRResult:
    text: str
    confidence: float       # 0.0–1.0
    engine_used: str        # "tesseract" | "google_document_ai" | "none"


def _tesseract_ocr(image: Image.Image) -> OCRResult:
    """Run Tesseract on a PIL Image. Returns text + mean word confidence."""
    try:
        import pytesseract

        # Get detailed output with confidence per word
        data = pytesseract.image_to_data(
            image,
            lang="eng",
            output_type=pytesseract.Output.DICT,
            config="--psm 6",
        )

        words = [
            (data["text"][i], int(data["conf"][i]))
            for i in range(len(data["text"]))
            if data["text"][i].strip() and int(data["conf"][i]) > 0
        ]

        if not words:
            return OCRResult(text="", confidence=0.0, engine_used="tesseract")

        full_text = pytesseract.image_to_string(image, lang="eng", config="--psm 6")
        mean_conf = sum(c for _, c in words) / len(words) / 100.0

        return OCRResult(text=full_text, confidence=mean_conf, engine_used="tesseract")

    except Exception as e:
        logger.warning(f"Tesseract OCR failed: {e}")
        return OCRResult(text="", confidence=0.0, engine_used="tesseract")


def _google_document_ai_ocr(image_bytes: bytes, mime_type: str = "image/png") -> OCRResult:
    """
    Cloud OCR via Google Document AI.
    Only called when Tesseract confidence is below threshold AND credentials exist.
    """
    try:
        from google.cloud import documentai_v1 as documentai
        from app.config import settings

        if not settings.google_document_ai_project:
            logger.debug("Google Document AI not configured — skipping cloud fallback")
            return OCRResult(text="", confidence=0.0, engine_used="google_document_ai")

        client = documentai.DocumentProcessorServiceClient()
        name = client.processor_path(
            settings.google_document_ai_project,
            settings.google_document_ai_location,
            settings.google_document_ai_processor_id,
        )

        raw_doc = documentai.RawDocument(content=image_bytes, mime_type=mime_type)
        request = documentai.ProcessRequest(name=name, raw_document=raw_doc)
        result = client.process_document(request=request)

        text = result.document.text
        # Google Document AI doesn't expose a single confidence score;
        # use presence of text as a proxy — treat as high confidence if text found
        confidence = 0.90 if text.strip() else 0.0

        return OCRResult(text=text, confidence=confidence, engine_used="google_document_ai")

    except ImportError:
        logger.debug("google-cloud-documentai not installed — cloud OCR unavailable")
        return OCRResult(text="", confidence=0.0, engine_used="google_document_ai")
    except Exception as e:
        logger.warning(f"Google Document AI OCR failed: {e}")
        return OCRResult(text="", confidence=0.0, engine_used="google_document_ai")


def ocr_image(image: Image.Image, image_bytes: bytes | None = None) -> OCRResult:
    """
    Run OCR on a PIL Image.
    1. Try Tesseract.
    2. If confidence < threshold, try Google Document AI.
    3. Return the best result.
    """
    result = _tesseract_ocr(image)
    logger.debug(f"Tesseract confidence: {result.confidence:.2f}")

    if result.confidence < OCR_CONFIDENCE_THRESHOLD:
        logger.info(
            f"Tesseract confidence {result.confidence:.2f} below threshold "
            f"{OCR_CONFIDENCE_THRESHOLD} — attempting cloud fallback"
        )
        if image_bytes is None:
            buf = io.BytesIO()
            image.save(buf, format="PNG")
            image_bytes = buf.getvalue()

        cloud_result = _google_document_ai_ocr(image_bytes)
        if cloud_result.confidence > result.confidence:
            logger.info(f"Using cloud OCR result (confidence {cloud_result.confidence:.2f})")
            return cloud_result

    return result


def ocr_file(file_path: Path) -> OCRResult:
    """Convenience wrapper: open an image file and run OCR."""
    image = Image.open(file_path)
    raw_bytes = file_path.read_bytes()
    return ocr_image(image, raw_bytes)

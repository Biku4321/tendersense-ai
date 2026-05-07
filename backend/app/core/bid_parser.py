"""
Bid Parser
----------
Given a bidder's document text and the list of criteria from the tender,
uses the LLM to extract the specific values that map to each criterion.

Handles variation in how bidders present the same information.
"""

import logging
from typing import Any

from app.models.bidder import Bidder, ExtractedValue
from app.models.tender import Criterion
from app.services.llm_service import call_llm_json

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are an expert at analysing government procurement bid documents.

Given:
1. A set of eligibility criteria from a tender document
2. All the text extracted from a bidder's submission documents

Your task is to find and extract the value or evidence for EACH criterion from the bidder's documents.

You must return ONLY valid JSON — no preamble, no explanation, no markdown.

For each criterion, return:
- criterion_id: the ID of the criterion you are matching
- raw_text: the exact passage from the bidder's document that is relevant (or "" if not found)
- parsed_value: the normalised value extracted, e.g. "8.2", "5", "true", "ISO 9001:2015" (or null if not found)
- source_document: the filename where this was found (or "not found")
- extraction_confidence: float 0.0–1.0 — how confident you are in this extraction
  - Use 0.9–1.0 for clear, unambiguous values
  - Use 0.5–0.8 for values inferred or partially legible
  - Use 0.0–0.4 for guessed or very unclear values
- note: any reason for low confidence, ambiguity, or missing information

Important rules:
- If information is simply not present, set parsed_value to null and confidence to 0.0
- Do NOT invent or guess values — reflect genuine uncertainty in the confidence score
- If the same information appears in multiple documents, use the most authoritative source
- For financial figures, extract the numeric value only (e.g. "8.2" for ₹8.2 crore)
- For boolean criteria (e.g. GST registration), use "true" or "false"
- For dates/validity, extract as-is (e.g. "valid till 31-03-2026")

Return a JSON object in this exact format:
{
  "extracted_values": [
    {
      "criterion_id": "...",
      "raw_text": "...",
      "parsed_value": "...",
      "source_document": "...",
      "extraction_confidence": 0.95,
      "note": "..."
    }
  ]
}
""".strip()


def _build_criteria_summary(criteria: list[Criterion]) -> str:
    lines = []
    for c in criteria:
        line = f"- ID: {c.id} | {c.label} | Required: {c.threshold} | Type: {c.type.value}"
        lines.append(line)
    return "\n".join(lines)


def _build_document_text(bidder: Bidder) -> str:
    """Concatenate all document texts with filename headers."""
    parts = []
    for doc in bidder.documents:
        header = f"=== Document: {doc.filename} ==="
        parts.append(f"{header}\n{doc.raw_text}")
    return "\n\n".join(parts)


def extract_bid_values(
    bidder: Bidder,
    criteria: list[Criterion],
) -> list[ExtractedValue]:
    """
    LLM call to extract criterion-mapped values from a bidder's documents.
    Returns list of ExtractedValue.
    """
    criteria_summary = _build_criteria_summary(criteria)
    doc_text = _build_document_text(bidder)

    user_prompt = f"""
Bidder name: {bidder.name}

Eligibility criteria to extract values for:
{criteria_summary}

Bidder's submitted documents (combined text):
<bidder_documents>
{doc_text[:14000]}
</bidder_documents>

Extract the value or evidence for each criterion from the bidder's documents.
""".strip()

    logger.info(f"Extracting bid values for bidder: {bidder.name}")
    result = call_llm_json(SYSTEM_PROMPT, user_prompt)

    extracted = []
    for item in result.get("extracted_values", []):
        try:
            ev = ExtractedValue(
                criterion_id=item["criterion_id"],
                raw_text=item.get("raw_text", ""),
                parsed_value=item.get("parsed_value"),
                source_document=item.get("source_document", "unknown"),
                extraction_confidence=float(item.get("extraction_confidence", 0.5)),
            )
            extracted.append(ev)
        except Exception as e:
            logger.warning(f"Skipping malformed extracted value {item}: {e}")

    # Ensure every criterion has an entry (even if not found)
    found_ids = {ev.criterion_id for ev in extracted}
    for c in criteria:
        if c.id not in found_ids:
            logger.info(f"No value found for criterion {c.id} in bidder {bidder.name}")
            extracted.append(
                ExtractedValue(
                    criterion_id=c.id,
                    raw_text="",
                    parsed_value=None,
                    source_document="not found",
                    extraction_confidence=0.0,
                )
            )

    return extracted

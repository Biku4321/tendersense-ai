"""
Criteria Extractor
------------------
Uses the LLM to extract structured eligibility criteria from tender document text.

Output: list[Criterion] with type, threshold, mandatory flag, and comparison operator.
"""

import logging
import uuid
from typing import Any

from app.models.tender import Criterion, CriterionType, TenderDocument
from app.services.llm_service import call_llm_json

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are an expert in government procurement and tender document analysis.
Your job is to extract ALL eligibility criteria from a tender document.

You must return ONLY valid JSON — no preamble, no explanation, no markdown.

For each criterion, extract:
- id: a short slug, e.g. "min_turnover", "gst_registration"
- label: a concise human-readable name, e.g. "Minimum Annual Turnover"
- type: one of ["financial", "technical", "experience", "compliance", "certification", "other"]
- mandatory: true if the criterion is explicitly required; false if optional/preferred
- raw_text: the exact text from the tender that describes this criterion
- threshold: the required value or limit, e.g. "₹5 crore", "3 projects", "valid"
- unit: the unit of the threshold, e.g. "INR crore", "count", "years", "boolean"
- comparison: how to compare the bidder's value against the threshold:
  - "gte" = bidder value must be >= threshold (e.g. turnover, project count)
  - "lte" = bidder value must be <= threshold
  - "equals" = must match exactly
  - "exists" = document/certification must simply exist and be valid
  - "contains" = value must contain the required text
- notes: any ambiguity, exception, or special condition you noticed

Return a JSON object in this exact format:
{
  "title": "<tender title if found, else null>",
  "issuing_authority": "<issuing department/organisation if found, else null>",
  "tender_number": "<tender number if found, else null>",
  "extraction_confidence": <float 0.0–1.0 reflecting your overall confidence>,
  "extraction_notes": "<any caveats about the extraction>",
  "criteria": [
    {
      "id": "...",
      "label": "...",
      "type": "...",
      "mandatory": true,
      "raw_text": "...",
      "threshold": "...",
      "unit": "...",
      "comparison": "...",
      "notes": "..."
    }
  ]
}
""".strip()


def extract_criteria(tender_text: str) -> dict[str, Any]:
    """
    Call the LLM to extract criteria from raw tender text.
    Returns the parsed JSON dict.
    """
    user_prompt = f"""
Extract all eligibility criteria from the following tender document.

<tender_document>
{tender_text[:12000]}
</tender_document>
""".strip()

    logger.info("Calling LLM to extract tender criteria...")
    result = call_llm_json(SYSTEM_PROMPT, user_prompt)
    logger.info(f"Extracted {len(result.get('criteria', []))} criteria from tender")
    return result


def build_tender_document(file_id: str, filename: str, raw_text: str) -> TenderDocument:
    """
    Full pipeline: parse text → LLM extraction → TenderDocument model.
    """
    extracted = extract_criteria(raw_text)

    criteria = []
    for item in extracted.get("criteria", []):
        try:
            c = Criterion(
                id=item.get("id") or str(uuid.uuid4())[:8],
                label=item["label"],
                type=CriterionType(item.get("type", "other")),
                mandatory=item.get("mandatory", True),
                raw_text=item.get("raw_text", ""),
                threshold=item.get("threshold"),
                unit=item.get("unit"),
                comparison=item.get("comparison"),
                notes=item.get("notes"),
            )
            criteria.append(c)
        except Exception as e:
            logger.warning(f"Skipping malformed criterion {item}: {e}")

    return TenderDocument(
        id=file_id,
        filename=filename,
        title=extracted.get("title"),
        issuing_authority=extracted.get("issuing_authority"),
        tender_number=extracted.get("tender_number"),
        raw_text=raw_text,
        criteria=criteria,
        extraction_confidence=extracted.get("extraction_confidence", 0.0),
        extraction_notes=extracted.get("extraction_notes"),
    )

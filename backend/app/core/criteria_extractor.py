import logging
import uuid
from typing import Any

from app.models.tender import Criterion, CriterionType, TenderDocument, TenderDeadline
from app.services.llm_service import call_llm_json

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are an expert in government procurement and tender document analysis.
Extract ALL eligibility criteria AND key dates from the tender document.

Return ONLY valid JSON — no preamble, no explanation, no markdown.

JSON format:
{
  "title": "<tender title or null>",
  "issuing_authority": "<department or null>",
  "tender_number": "<tender number or null>",
  "estimated_value": "<contract value if mentioned or null>",
  "category": "<procurement category e.g. 'IT Hardware', 'Security Services' or null>",
  "extraction_confidence": <float 0.0-1.0>,
  "extraction_notes": "<any caveats>",
  "deadlines": [
    {"label": "<e.g. Bid Submission>", "date": "<DD Mon YYYY or null>", "description": "<any notes>"}
  ],
  "criteria": [
    {
      "id": "<short slug e.g. min_turnover>",
      "label": "<concise name>",
      "type": "<financial|technical|experience|compliance|certification|other>",
      "mandatory": <true|false>,
      "raw_text": "<exact text from document>",
      "threshold": "<required value e.g. Rs 50 lakh>",
      "unit": "<INR lakh|years|count|boolean|etc>",
      "comparison": "<gte|lte|equals|exists|contains>",
      "weight": <1.0 for normal, 2.0 for critical, 0.5 for minor>,
      "notes": "<any ambiguity>"
    }
  ]
}
""".strip()


def extract_criteria(tender_text: str) -> dict[str, Any]:
    user_prompt = f"Extract all eligibility criteria and deadlines from this tender document.\n\n<tender_document>\n{tender_text[:12000]}\n</tender_document>"
    logger.info("Calling LLM to extract tender criteria...")
    result = call_llm_json(SYSTEM_PROMPT, user_prompt)
    logger.info(f"Extracted {len(result.get('criteria', []))} criteria, {len(result.get('deadlines', []))} deadlines")
    return result


def build_tender_document(file_id: str, filename: str, raw_text: str) -> TenderDocument:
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
                weight=float(item.get("weight", 1.0)),
            )
            criteria.append(c)
        except Exception as e:
            logger.warning(f"Skipping malformed criterion {item}: {e}")

    deadlines = []
    for d in extracted.get("deadlines", []):
        try:
            deadlines.append(TenderDeadline(
                label=d.get("label", "Unknown"),
                date=d.get("date"),
                description=d.get("description"),
            ))
        except Exception as e:
            logger.warning(f"Skipping malformed deadline {d}: {e}")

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
        deadlines=deadlines,
        estimated_value=extracted.get("estimated_value"),
        category=extracted.get("category"),
    )

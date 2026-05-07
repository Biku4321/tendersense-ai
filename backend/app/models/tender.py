from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class CriterionType(str, Enum):
    FINANCIAL = "financial"
    TECHNICAL = "technical"
    EXPERIENCE = "experience"
    COMPLIANCE = "compliance"
    CERTIFICATION = "certification"
    OTHER = "other"


class Criterion(BaseModel):
    id: str
    label: str                          # Human-readable name, e.g. "Minimum Annual Turnover"
    type: CriterionType
    mandatory: bool = True
    raw_text: str                       # Exact text from tender document
    threshold: Optional[str] = None    # e.g. "₹5 crore", "3 projects", "valid"
    unit: Optional[str] = None         # e.g. "INR crore", "count", "boolean"
    comparison: Optional[str] = None   # e.g. "gte", "gte", "equals"
    notes: Optional[str] = None        # Any extraction notes or caveats


class TenderDocument(BaseModel):
    id: str
    filename: str
    title: Optional[str] = None
    issuing_authority: Optional[str] = None
    tender_number: Optional[str] = None
    raw_text: str = ""
    criteria: list[Criterion] = Field(default_factory=list)
    extraction_confidence: float = 0.0  # 0–1
    extraction_notes: Optional[str] = None

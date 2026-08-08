from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum
from datetime import datetime


class CriterionType(str, Enum):
    FINANCIAL = "financial"
    TECHNICAL = "technical"
    EXPERIENCE = "experience"
    COMPLIANCE = "compliance"
    CERTIFICATION = "certification"
    OTHER = "other"


class Criterion(BaseModel):
    id: str
    label: str
    type: CriterionType
    mandatory: bool = True
    raw_text: str
    threshold: Optional[str] = None
    unit: Optional[str] = None
    comparison: Optional[str] = None
    notes: Optional[str] = None
    weight: float = 1.0


class TenderDeadline(BaseModel):
    label: str
    date: Optional[str] = None
    description: Optional[str] = None


class TenderDocument(BaseModel):
    id: str
    filename: str
    title: Optional[str] = None
    issuing_authority: Optional[str] = None
    tender_number: Optional[str] = None
    raw_text: str = ""
    criteria: list[Criterion] = Field(default_factory=list)
    extraction_confidence: float = 0.0
    extraction_notes: Optional[str] = None
    deadlines: list[TenderDeadline] = Field(default_factory=list)
    estimated_value: Optional[str] = None
    category: Optional[str] = None


class CriteriaTemplate(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    category: str = "general"
    criteria: list[Criterion]
    created_at: datetime = Field(default_factory=datetime.utcnow)
    usage_count: int = 0
